"""Mocked CLI contracts for routing-eval lint, replay, and live capture."""
import contextlib
import hashlib
import importlib.machinery
import importlib.util
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import call, patch

from routing_evidence import normalise_claude_events


ROOT = Path(__file__).resolve().parents[4]
SCRIPT = ROOT / "bin" / "check-evals"
FLOW = "core:flow"
PROMPT = "PRIVATE_PROMPT_SENTINEL: start a project from my idea"
TRACE_SCHEMA = "field-kit.routing-trace/1"
TRACE_VERSION = 1
HOST_FORMAT = "claude.stream-json"
KNOWN = {FLOW}


def load_evaluator():
    loader = importlib.machinery.SourceFileLoader("check_evals_under_test", str(SCRIPT))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_evals = load_evaluator()


def process_result(code=0, stdout="", stderr=""):
    return subprocess.CompletedProcess(args=[], returncode=code, stdout=stdout, stderr=stderr)


def events_for_skill(skill=FLOW):
    return [
        {"type": "system", "subtype": "init", "session_id": "synthetic"},
        {
            "type": "assistant",
            "message": {
                "type": "message",
                "role": "assistant",
                "content": [{"type": "tool_use", "id": "toolu-1", "name": "Skill", "input": {"skill": skill}}],
            },
        },
        {
            "type": "user",
            "message": {
                "type": "message",
                "role": "user",
                "content": [{"type": "tool_result", "tool_use_id": "toolu-1", "is_error": False, "content": "loaded"}],
            },
        },
        {"type": "result", "subtype": "success", "is_error": False},
    ]


def jsonl(events):
    return ("\n".join(json.dumps(event, separators=(",", ":")) for event in events) + "\n").encode()


def host_help():
    return process_result(stdout="Usage: claude -p PROMPT --output-format <format> --verbose\nFormats: json, stream-json\n")


def host_version():
    return process_result(stdout="Claude Code 1.2.3\n")


def sidecar_for(trace_bytes, case_id="case-one", **overrides):
    base_observation = normalise_claude_events(events_for_skill(), 0, KNOWN)
    sidecar = {
        "schema": TRACE_SCHEMA,
        "version": TRACE_VERSION,
        "case_id": case_id,
        "host": "claude",
        "host_format": HOST_FORMAT,
        "host_version": "Claude Code 1.2.3",
        "normalizer_schema": "field-kit.routing-observation/1",
        "process_exit": 0,
        "timed_out": False,
        "trace_sha256": hashlib.sha256(trace_bytes).hexdigest(),
        "delivery_mode": "natural",
        "capabilities": base_observation["capabilities"],
    }
    sidecar.update(overrides)
    return sidecar


class CheckEvaluationsCliTests(unittest.TestCase):
    def invoke(self, args):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            if callable(getattr(check_evals, "main", None)):
                code = check_evals.main(args)
            elif args == []:
                code = check_evals.lint()
            elif args == ["--run"]:
                code = check_evals.run()
            else:
                raise AssertionError("legacy evaluator has no CLI entry point for this option")
        return code, stdout.getvalue(), stderr.getvalue()

    @contextlib.contextmanager
    def cases(self, root, expect=FLOW, prompt=PROMPT, skills=None):
        case_file = root / "case-one.md"
        cases = [(case_file, {"expect": expect}, prompt)]
        skills = skills if skills is not None else {FLOW: True}
        with (
            patch.object(check_evals, "ROOT", root),
            patch.object(check_evals, "CASES", root / "evals" / "routing"),
            patch.object(check_evals, "load_cases", return_value=cases),
            patch.object(check_evals, "routable_skills", return_value=skills),
        ):
            yield cases

    def run_side_effect(self, trace, code=0):
        def run(argv, **kwargs):
            if argv == ["claude", "--help"]:
                return host_help()
            if argv == ["claude", "--version"]:
                return host_version()
            return process_result(code=code, stdout=trace, stderr="PRIVATE_STDERR_SENTINEL")
        return run

    def test_offline_lint_checks_every_existing_case_without_subprocesses(self):
        cases = [p for p in (ROOT / "evals" / "routing").glob("*.md") if p.name != "README.md"]
        with patch.object(check_evals.subprocess, "run") as run_mock:
            code, stdout, _ = self.invoke([])
        self.assertEqual(code, 0)
        self.assertIn(f"{len(cases)} case(s) lint clean", stdout)
        run_mock.assert_not_called()

    def test_live_mode_checks_host_then_uses_exact_stream_json_argv(self):
        trace = jsonl(events_for_skill()).decode()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.cases(root):
                with patch.object(check_evals.subprocess, "run", side_effect=self.run_side_effect(trace)) as run_mock:
                    code, stdout, stderr = self.invoke(["--run"])
        self.assertEqual(code, 0)
        calls = run_mock.call_args_list
        self.assertGreaterEqual(len(calls), 3)
        self.assertEqual(calls[0].args[0], ["claude", "--help"])
        self.assertEqual(calls[1].args[0], ["claude", "--version"])
        self.assertEqual(
            calls[2].args[0],
            ["claude", "-p", PROMPT, "--output-format", "stream-json", "--verbose"],
        )
        self.assertLessEqual(calls[2].kwargs["timeout"], 300)
        self.assertFalse(calls[2].kwargs.get("shell", False))
        self.assertNotIn(PROMPT, stdout + stderr)
        self.assertNotIn("PRIVATE_STDERR_SENTINEL", stdout + stderr)

    def test_final_prose_mention_does_not_count_as_skill_selection(self):
        trace = jsonl([
            {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "I used core:flow."}]}},
            {"type": "result", "subtype": "success", "is_error": False},
        ]).decode()
        with tempfile.TemporaryDirectory() as directory:
            with self.cases(Path(directory)):
                with patch.object(check_evals.subprocess, "run", side_effect=self.run_side_effect(trace)):
                    code, stdout, _ = self.invoke(["--run"])
        self.assertEqual(code, 1)
        self.assertIn("FAIL     case-one", stdout)
        self.assertNotIn(FLOW, stdout)
        self.assertNotIn("I used core:flow", stdout)

    def test_failed_process_is_unobserved_and_returns_two(self):
        trace = jsonl(events_for_skill()).decode()
        with tempfile.TemporaryDirectory() as directory:
            with self.cases(Path(directory)):
                with patch.object(check_evals.subprocess, "run", side_effect=self.run_side_effect(trace, code=3)):
                    code, stdout, _ = self.invoke(["--run"])
        self.assertEqual(code, 2)
        self.assertIn("UNKNOWN  case-one", stdout)

    def test_timeout_is_recorded_as_unknown_without_leaking_partial_output(self):
        timeout = subprocess.TimeoutExpired(
            cmd=["claude", "-p", PROMPT],
            timeout=300,
            output=b"PRIVATE_PARTIAL_TRACE",
            stderr=b"PRIVATE_TIMEOUT_STDERR",
        )
        def timeout_run(argv, **kwargs):
            if argv == ["claude", "--help"]:
                return host_help()
            if argv == ["claude", "--version"]:
                return host_version()
            raise timeout
        with tempfile.TemporaryDirectory() as directory:
            with self.cases(Path(directory)):
                with patch.object(check_evals.subprocess, "run", side_effect=timeout_run):
                    code, stdout, stderr = self.invoke(["--run"])
        self.assertEqual(code, 2)
        self.assertIn("UNKNOWN  case-one", stdout)
        for secret in ("PRIVATE_PARTIAL_TRACE", "PRIVATE_TIMEOUT_STDERR", PROMPT):
            self.assertNotIn(secret, stdout + stderr)

    def test_timeout_evidence_sidecar_records_timeout_and_cannot_pass_on_replay(self):
        timeout = subprocess.TimeoutExpired(
            cmd=["claude", "-p", PROMPT],
            timeout=300,
            output=jsonl(events_for_skill()),
            stderr=b"PRIVATE_TIMEOUT_STDERR",
        )

        def timeout_run(argv, **kwargs):
            if argv == ["claude", "--help"]:
                return host_help()
            if argv == ["claude", "--version"]:
                return host_version()
            raise timeout

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            evidence_dir = root / "evidence"
            with self.cases(root):
                with patch.object(check_evals.subprocess, "run", side_effect=timeout_run):
                    code, stdout, stderr = self.invoke(["--run", "--evidence-dir", str(evidence_dir)])
            self.assertEqual(code, 2)
            self.assertIn("UNKNOWN  case-one", stdout)
            sidecar = json.loads((evidence_dir / "case-one.meta.json").read_text())
            self.assertTrue(sidecar["timed_out"])
            self.assertIsNone(sidecar["process_exit"])
            self.assertNotIn("PRIVATE_TIMEOUT_STDERR", stdout + stderr)
            with self.cases(root), patch.object(check_evals.subprocess, "run") as run_mock:
                replay_code, replay_stdout, _ = self.invoke(["--trace-dir", str(evidence_dir)])
            self.assertEqual(replay_code, 2)
            self.assertIn("UNKNOWN  case-one", replay_stdout)
            run_mock.assert_not_called()

    def test_malformed_json_and_missing_terminal_are_unobserved(self):
        traces = [
            "{this is not json}\n",
            jsonl([{ "type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "done"}]}}]).decode(),
        ]
        for trace in traces:
            with self.subTest(trace=trace[:12]), tempfile.TemporaryDirectory() as directory:
                with self.cases(Path(directory)):
                    with patch.object(check_evals.subprocess, "run", side_effect=self.run_side_effect(trace)):
                        code, stdout, _ = self.invoke(["--run"])
            self.assertEqual(code, 2)
            self.assertIn("UNKNOWN  case-one", stdout)

    def test_trace_replay_requires_hash_bound_sidecar_and_scores_structured_events(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            trace_dir = root / "traces"
            trace_dir.mkdir()
            trace_path = trace_dir / "case-one.jsonl"
            metadata_path = trace_dir / "case-one.meta.json"
            trace_bytes = jsonl(events_for_skill())
            trace_path.write_bytes(trace_bytes)
            metadata_path.write_text(json.dumps(sidecar_for(trace_bytes)))
            with self.cases(root):
                with patch.object(check_evals.subprocess, "run") as run_mock:
                    code, stdout, _ = self.invoke(["--trace-dir", str(trace_dir)])
            self.assertEqual(code, 0)
            self.assertIn("PASS     case-one", stdout)
            run_mock.assert_not_called()

    def test_installed_deferred_skill_is_a_measured_false_positive(self):
        deferred = "core:action-first"
        skills = {FLOW: True, deferred: False}
        trace_bytes = jsonl(events_for_skill(deferred))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            trace_dir = root / "traces"
            trace_dir.mkdir()
            (trace_dir / "case-one.jsonl").write_bytes(trace_bytes)
            (trace_dir / "case-one.meta.json").write_text(json.dumps(sidecar_for(trace_bytes)))
            with self.cases(root, expect="none", skills=skills):
                code, stdout, _ = self.invoke(["--trace-dir", str(trace_dir)])
            self.assertEqual(code, 1)
            self.assertIn("FAIL     case-one", stdout)

            with self.cases(root, expect="none", skills=skills):
                with patch.object(
                    check_evals.subprocess, "run", side_effect=self.run_side_effect(trace_bytes.decode())
                ):
                    live_code, live_stdout, _ = self.invoke(["--run"])
            self.assertEqual(live_code, 1)
            self.assertIn("FAIL     case-one", live_stdout)

            with self.cases(root, expect=deferred, skills=skills):
                with patch.object(check_evals.subprocess, "run") as run_mock:
                    config_code, _, _ = self.invoke(["--run"])
            self.assertEqual(config_code, 2)
            run_mock.assert_not_called()

    def test_malformed_json_event_type_returns_unknown_without_traceback(self):
        trace_bytes = b'{"type":[]}\n'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            trace_dir = root / "traces"
            trace_dir.mkdir()
            (trace_dir / "case-one.jsonl").write_bytes(trace_bytes)
            (trace_dir / "case-one.meta.json").write_text(json.dumps(sidecar_for(trace_bytes)))
            with self.cases(root):
                code, stdout, stderr = self.invoke(["--trace-dir", str(trace_dir)])
        self.assertEqual(code, 2)
        self.assertIn("UNKNOWN  case-one", stdout)
        self.assertNotIn("Traceback", stdout + stderr)

    def test_json_decoder_recursion_returns_unknown_without_traceback(self):
        trace_bytes = b'{"type":"future"}\n'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            trace_dir = root / "traces"
            trace_dir.mkdir()
            (trace_dir / "case-one.jsonl").write_bytes(trace_bytes)
            (trace_dir / "case-one.meta.json").write_text(json.dumps(sidecar_for(trace_bytes)))
            original_loads = check_evals.json.loads

            def recursive_loads(value, *args, **kwargs):
                if value == '{"type":"future"}':
                    raise RecursionError("private parser sentinel")
                return original_loads(value, *args, **kwargs)

            with self.cases(root):
                with patch.object(check_evals.json, "loads", side_effect=recursive_loads):
                    code, stdout, stderr = self.invoke(["--trace-dir", str(trace_dir)])
        self.assertEqual(code, 2)
        self.assertIn("UNKNOWN  case-one", stdout)
        self.assertNotIn("Traceback", stdout + stderr)

    def test_normalizer_recursion_returns_unknown_without_traceback(self):
        trace_bytes = jsonl(events_for_skill())
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            trace_dir = root / "traces"
            trace_dir.mkdir()
            (trace_dir / "case-one.jsonl").write_bytes(trace_bytes)
            (trace_dir / "case-one.meta.json").write_text(json.dumps(sidecar_for(trace_bytes)))
            original_normalizer = check_evals.normalise_claude_events

            def recursive_normalizer(events, process_exit, known_skills):
                if events:
                    raise RecursionError("private normalizer sentinel")
                return original_normalizer(events, process_exit, known_skills)

            with self.cases(root):
                with patch.object(
                    check_evals, "normalise_claude_events", side_effect=recursive_normalizer
                ):
                    code, stdout, stderr = self.invoke(["--trace-dir", str(trace_dir)])
        self.assertEqual(code, 2)
        self.assertIn("UNKNOWN  case-one", stdout)
        self.assertNotIn("Traceback", stdout + stderr)

    def test_sidecar_decoder_recursion_returns_unknown_without_traceback(self):
        trace_bytes = jsonl(events_for_skill())
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            trace_dir = root / "traces"
            trace_dir.mkdir()
            (trace_dir / "case-one.jsonl").write_bytes(trace_bytes)
            sidecar_path = trace_dir / "case-one.meta.json"
            sidecar_path.write_text(json.dumps(sidecar_for(trace_bytes)))
            sidecar_text = sidecar_path.read_text()
            original_loads = check_evals.json.loads

            def recursive_loads(value, *args, **kwargs):
                if value == sidecar_text:
                    raise RecursionError("private sidecar parser sentinel")
                return original_loads(value, *args, **kwargs)

            with self.cases(root):
                with patch.object(check_evals.json, "loads", side_effect=recursive_loads):
                    code, stdout, stderr = self.invoke(["--trace-dir", str(trace_dir)])
        self.assertEqual(code, 2)
        self.assertIn("UNKNOWN  case-one", stdout)
        self.assertNotIn("Traceback", stdout + stderr)

    def test_missing_trace_file_or_sidecar_is_unknown(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            trace_dir = root / "traces"
            trace_dir.mkdir()
            with self.cases(root):
                code, stdout, _ = self.invoke(["--trace-dir", str(trace_dir)])
            self.assertEqual(code, 2)
            self.assertIn("UNKNOWN  case-one", stdout)
            trace_bytes = jsonl(events_for_skill())
            (trace_dir / "case-one.jsonl").write_bytes(trace_bytes)
            with self.cases(root):
                code, stdout, _ = self.invoke(["--trace-dir", str(trace_dir)])
            self.assertEqual(code, 2)
            self.assertIn("UNKNOWN  case-one", stdout)

    def test_hash_mismatch_and_missing_capabilities_never_pass(self):
        for changes in ({"trace_sha256": "0" * 64}, {"capabilities": None}):
            with self.subTest(changes=changes), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                trace_dir = root / "traces"
                trace_dir.mkdir()
                trace_bytes = jsonl(events_for_skill())
                (trace_dir / "case-one.jsonl").write_bytes(trace_bytes)
                metadata = sidecar_for(trace_bytes)
                metadata.update(changes)
                (trace_dir / "case-one.meta.json").write_text(json.dumps(metadata))
                with self.cases(root):
                    code, stdout, _ = self.invoke(["--trace-dir", str(trace_dir)])
                self.assertEqual(code, 2)
                self.assertIn("UNKNOWN  case-one", stdout)

    def test_missing_exit_timeout_or_delivery_metadata_never_defaults_to_success(self):
        omissions = (
            ("process_exit", None),
            ("timed_out", None),
            ("delivery_mode", None),
        )
        for field, value in omissions:
            with self.subTest(field=field), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                trace_dir = root / "traces"
                trace_dir.mkdir()
                trace_bytes = jsonl(events_for_skill())
                (trace_dir / "case-one.jsonl").write_bytes(trace_bytes)
                metadata = sidecar_for(trace_bytes)
                metadata.pop(field)
                (trace_dir / "case-one.meta.json").write_text(json.dumps(metadata))
                with self.cases(root):
                    code, stdout, _ = self.invoke(["--trace-dir", str(trace_dir)])
                self.assertEqual(code, 2)
                self.assertIn("UNKNOWN  case-one", stdout)

    def test_trace_and_sidecar_size_limits_reject_oversized_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            trace_dir = root / "traces"
            trace_dir.mkdir()
            trace_bytes = jsonl(events_for_skill())
            trace_path = trace_dir / "case-one.jsonl"
            metadata_path = trace_dir / "case-one.meta.json"
            trace_path.write_bytes(trace_bytes)
            metadata_path.write_text(json.dumps(sidecar_for(trace_bytes)))
            with self.cases(root), patch.object(check_evals, "MAX_TRACE_BYTES", len(trace_bytes) - 1):
                code, stdout, _ = self.invoke(["--trace-dir", str(trace_dir)])
            self.assertEqual(code, 2)
            self.assertIn("UNKNOWN  case-one", stdout)
            with self.cases(root), patch.object(check_evals, "MAX_SIDECAR_BYTES", 8):
                code, stdout, _ = self.invoke(["--trace-dir", str(trace_dir)])
            self.assertEqual(code, 2)
            self.assertIn("UNKNOWN  case-one", stdout)

    def test_replay_reads_are_bounded_if_a_file_grows_after_size_check(self):
        class ReadSpy(io.BytesIO):
            def __init__(self, value):
                super().__init__(value)
                self.requested_sizes = []

            def read(self, size=-1):
                self.requested_sizes.append(size)
                return super().read(size)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            trace_dir = root / "traces"
            trace_dir.mkdir()
            trace_path = trace_dir / "case-one.jsonl"
            sidecar_path = trace_dir / "case-one.meta.json"
            trace_path.write_bytes(b"{}\n")
            sidecar_path.write_text("{}")
            original_open = Path.open
            trace_content = b"{}\n" * 100
            trace_spy = ReadSpy(trace_content)

            def growing_open(path, *args, **kwargs):
                if path == trace_path:
                    return trace_spy
                return original_open(path, *args, **kwargs)

            with (
                self.cases(root),
                patch.object(check_evals, "MAX_TRACE_BYTES", 64),
                patch.object(Path, "open", growing_open),
            ):
                code, stdout, _ = self.invoke(["--trace-dir", str(trace_dir)])
        self.assertEqual(code, 2)
        self.assertIn("UNKNOWN  case-one", stdout)
        self.assertEqual(trace_spy.requested_sizes, [65])

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            trace_dir = root / "traces"
            trace_dir.mkdir()
            trace_path = trace_dir / "case-one.jsonl"
            sidecar_path = trace_dir / "case-one.meta.json"
            trace_path.write_bytes(b"{}\n")
            sidecar_path.write_text("{}")
            original_open = Path.open
            sidecar_spy = ReadSpy(b"{}" * 100)

            def growing_sidecar_open(path, *args, **kwargs):
                if path == sidecar_path:
                    return sidecar_spy
                return original_open(path, *args, **kwargs)

            with (
                self.cases(root),
                patch.object(check_evals, "MAX_SIDECAR_BYTES", 64),
                patch.object(Path, "open", growing_sidecar_open),
            ):
                code, stdout, _ = self.invoke(["--trace-dir", str(trace_dir)])
        self.assertEqual(code, 2)
        self.assertIn("UNKNOWN  case-one", stdout)
        self.assertEqual(sidecar_spy.requested_sizes, [65])

    def test_host_format_mismatch_is_unobserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            trace_dir = root / "traces"
            trace_dir.mkdir()
            trace_bytes = jsonl(events_for_skill())
            (trace_dir / "case-one.jsonl").write_bytes(trace_bytes)
            metadata = sidecar_for(trace_bytes, host_format="claude.json")
            (trace_dir / "case-one.meta.json").write_text(json.dumps(metadata))
            with self.cases(root):
                code, stdout, _ = self.invoke(["--trace-dir", str(trace_dir)])
        self.assertEqual(code, 2)
        self.assertIn("UNKNOWN  case-one", stdout)

    def test_live_raw_trace_is_saved_only_when_explicit_and_never_overwritten(self):
        trace = jsonl(events_for_skill()).decode()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.cases(root):
                with patch.object(check_evals.subprocess, "run", side_effect=self.run_side_effect(trace)):
                    code, _, _ = self.invoke(["--run"])
            self.assertEqual(code, 0)
            self.assertFalse((root / "case-one.jsonl").exists())
            evidence_dir = root / "evidence"
            with self.cases(root):
                with patch.object(check_evals.subprocess, "run", side_effect=self.run_side_effect(trace)):
                    code, _, _ = self.invoke(["--run", "--evidence-dir", str(evidence_dir)])
            self.assertEqual(code, 0)
            saved_trace = (evidence_dir / "case-one.jsonl").read_bytes()
            metadata = json.loads((evidence_dir / "case-one.meta.json").read_text())
            self.assertEqual(saved_trace, trace.encode())
            self.assertEqual(metadata["trace_sha256"], hashlib.sha256(saved_trace).hexdigest())
            with self.cases(root):
                with patch.object(check_evals.subprocess, "run") as run_mock:
                    code, stdout, _ = self.invoke(["--run", "--evidence-dir", str(evidence_dir)])
            self.assertEqual(code, 2)
            run_mock.assert_not_called()

    def test_live_sidecar_records_reported_delivery_mode(self):
        events = events_for_skill()
        events[0]["injected"] = True
        trace = jsonl(events).decode()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            evidence_dir = root / "evidence"
            with self.cases(root):
                with patch.object(check_evals.subprocess, "run", side_effect=self.run_side_effect(trace)):
                    code, stdout, _ = self.invoke(["--run", "--evidence-dir", str(evidence_dir)])
            sidecar = json.loads((evidence_dir / "case-one.meta.json").read_text())
        self.assertEqual(code, 2)
        self.assertIn("UNKNOWN  case-one", stdout)
        self.assertEqual(sidecar["delivery_mode"], "explicit")

    def test_invalid_mode_combinations_return_two(self):
        code, _, _ = self.invoke(["--run", "--trace-dir", "traces"])
        self.assertEqual(code, 2)

    def test_unsupported_runtime_flags_stop_before_case_invocations(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.cases(Path(directory)):
                with patch.object(check_evals.subprocess, "run", return_value=process_result(stdout="Usage: claude -p PROMPT")) as run_mock:
                    code, _, _ = self.invoke(["--run"])
        self.assertEqual(code, 2)
        self.assertEqual(run_mock.call_count, 1)
        self.assertEqual(run_mock.call_args.args[0], ["claude", "--help"])


if __name__ == "__main__":
    unittest.main()
