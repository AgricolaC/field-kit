"""Contract tests for bin/fk-trace and the subagent_gate -> trace_store seam."""
from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
HOOKS_DIR = REPO_ROOT / "plugins" / "core" / "hooks"
FK_TRACE = REPO_ROOT / "bin" / "fk-trace"

if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

import trace_store  # noqa: E402


FIXTURE = {
    "hook_event_name": "PostToolUse",
    "tool_name": "Agent",
    "session_id": "11111111-2222-3333-4444-555555555555",
    "tool_use_id": "toolu_fixture01",
    "effort": "high",
    "permission_mode": "default",
    "duration_ms": 4100,
    "tool_input": {
        "description": "probe",
        "subagent_type": "core:researcher",
        "prompt": "[plan:fixture-plan/probe] Question: ...",
    },
    "tool_response": {
        "agentId": "a0fixture0000001",
        "agentType": "core:researcher",
        "status": "completed",
        "resolvedModel": "claude-opus-5-5",
        "totalTokens": 9313,
        "totalDurationMs": 4096,
        "totalToolUseCount": 1,
        "prompt": "[plan:fixture-plan/probe] Question: ...",
        "content": [],
        "usage": {
            "input_tokens": 12,
            "output_tokens": 301,
            "cache_read_input_tokens": 8000,
            "cache_creation_input_tokens": 1000,
        },
    },
}

ROLE = {"name": "probe", "agent": "researcher", "model": "opus", "effort": "high"}


class FkTraceCliTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name)
        self.env = {**os.environ, "FIELD_KIT_STATE": str(self.state)}

    def run_trace(self, *args: str, state_env: Path | None = None) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, "FIELD_KIT_STATE": str(state_env or self.state)}
        return subprocess.run(
            [str(FK_TRACE), *args],
            env=env,
            capture_output=True,
            text=True,
        )

    def test_json_output_exits_0_with_fixture_totals(self):
        trace_store.record_spawn(
            self.state,
            plan_id="fixture-plan",
            digest="abc123",
            role=ROLE,
            harness="claude",
            tool="Agent",
            entry_index=0,
            raw=json.dumps(FIXTURE),
        )
        res = self.run_trace("fixture-plan", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual(data["plan"], "fixture-plan")
        self.assertEqual(data["incomplete"], 0)
        self.assertEqual(data["total"]["spawns"], 1)
        self.assertEqual(data["total"]["duration_ms"], 4096)
        self.assertEqual(data["total"]["tool_calls"], 1)
        self.assertEqual(data["total"]["final_context_tokens_max"], 9313)
        self.assertIsNone(data["total"]["spend_tokens"])
        self.assertEqual(data["total"]["spend_reason"], trace_store.SPEND_REASON)

    def test_text_output_and_state_flag_overrides_env(self):
        real_state = self.state / "real"
        decoy_state = self.state / "decoy"
        decoy_state.mkdir()
        trace_store.record_spawn(
            real_state,
            plan_id="fixture-plan",
            digest="abc123",
            role=ROLE,
            harness="claude",
            tool="Agent",
            entry_index=0,
            raw=json.dumps(FIXTURE),
        )
        res = self.run_trace("fixture-plan", "--state", str(real_state), state_env=decoy_state)
        self.assertEqual(res.returncode, 0, res.stderr)
        lines = res.stdout.strip().splitlines()
        self.assertEqual(len(lines), 3)
        self.assertIn("probe", lines[0])
        self.assertIn("total", lines[1])
        self.assertIn("9313", lines[1])
        self.assertIn("spend=-", lines[1])
        self.assertIn(trace_store.SPEND_REASON, lines[2])
        self.assertEqual(res.stdout.count(trace_store.SPEND_REASON), 1)

    def test_incomplete_row_exits_2(self):
        trace_store.record_spawn(
            self.state,
            plan_id="fixture-plan",
            digest="abc123",
            role=ROLE,
            harness="claude",
            tool="Agent",
            entry_index=0,
            raw=json.dumps(FIXTURE),
        )
        no_usage = {
            "hook_event_name": "PostToolUse",
            "tool_name": "mcp__t3-code__delegate_task",
            "session_id": "11111111-2222-3333-4444-555555555555",
            "tool_use_id": "toolu_no_usage",
        }
        trace_store.record_spawn(
            self.state,
            plan_id="fixture-plan",
            digest="abc123",
            role=ROLE,
            harness="claude",
            tool="mcp__t3-code__delegate_task",
            entry_index=0,
            raw=json.dumps(no_usage),
        )
        res = self.run_trace("fixture-plan")
        self.assertEqual(res.returncode, 2)
        self.assertIn("incomplete=1", res.stdout)

    def test_unknown_plan_exits_1_with_prefixed_stderr(self):
        trace_store.record_spawn(
            self.state,
            plan_id="fixture-plan",
            digest="abc123",
            role=ROLE,
            harness="claude",
            tool="Agent",
            entry_index=0,
            raw=json.dumps(FIXTURE),
        )
        res = self.run_trace("no-such-plan")
        self.assertEqual(res.returncode, 1)
        err_lines = res.stderr.strip().splitlines()
        self.assertEqual(len(err_lines), 1)
        self.assertTrue(err_lines[0].startswith("fk-trace:"), res.stderr)
        self.assertIn("no spawns recorded", err_lines[0])

    def test_missing_store_exits_1_with_prefixed_stderr(self):
        res = self.run_trace("fixture-plan")
        self.assertEqual(res.returncode, 1)
        err_lines = res.stderr.strip().splitlines()
        self.assertEqual(len(err_lines), 1)
        self.assertTrue(err_lines[0].startswith("fk-trace:"), res.stderr)
        self.assertIn("missing trace store", err_lines[0])

    def test_newer_store_version_exits_1_with_prefixed_stderr(self):
        db = trace_store.store_path(self.state)
        db.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(db) as conn:
            conn.execute(f"PRAGMA user_version = {trace_store.SCHEMA_VERSION + 1}")
        res = self.run_trace("fixture-plan")
        self.assertEqual(res.returncode, 1)
        err_lines = res.stderr.strip().splitlines()
        self.assertEqual(len(err_lines), 1)
        self.assertTrue(err_lines[0].startswith("fk-trace:"), res.stderr)
        self.assertIn("schema version", err_lines[0])
        self.assertIn("newer", err_lines[0])

    def test_unreadable_store_exits_1_with_prefixed_stderr(self):
        db = trace_store.store_path(self.state)
        db.parent.mkdir(parents=True, exist_ok=True)
        db.write_bytes(b"not a sqlite database")
        res = self.run_trace("fixture-plan")
        self.assertEqual(res.returncode, 1)
        err_lines = res.stderr.strip().splitlines()
        self.assertEqual(len(err_lines), 1)
        self.assertTrue(err_lines[0].startswith("fk-trace:"), res.stderr)
        self.assertIn("cannot read trace store", err_lines[0])

    def test_help_does_not_promise_token_use(self):
        proc = subprocess.run([sys.executable, str(FK_TRACE), "--help"], text=True, capture_output=True)
        self.assertEqual(proc.returncode, 0)
        self.assertNotIn("token use", proc.stdout)


ASK_SUBAGENT = REPO_ROOT / "plugins" / "core" / "hooks" / "ask-subagent.sh"

FIXTURE_PLAN = {
    "id": "fixture-plan",
    "goal": "probe",
    "roles": [
        {
            "name": "probe",
            "agent": "researcher",
            "model": "inherit",
            "max": 5,
            "write_scope": [],
            "deliverable": "findings",
        }
    ],
}

AGY_PLAN = {
    "id": "agy",
    "roles": [
        {
            "name": "parser",
            "model": "inherit",
            "max": 4,
            "write_scope": ["src/parser.rs"],
            "deliverable": "diff",
        }
    ],
}

AGY_ADD = {
    "toolCall": {
        "name": "swarm",
        "args": {
            "action": '"add"',
            "name": '"parser"',
            "brief": '"own src/parser.rs [plan:agy/parser]"',
        },
    },
    "conversationId": "c1",
}


class GateLedgerContractTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name)

    def write_plan(self, state: Path, plan: dict) -> None:
        plans_dir = state / "plans"
        plans_dir.mkdir(parents=True, exist_ok=True)
        (plans_dir / f"{plan['id']}.json").write_text(json.dumps(plan))

    def run_post(
        self,
        state: Path,
        payload: str,
        *args: str,
        timeout: float | None = None,
    ) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, "FIELD_KIT_STATE": str(state)}
        return subprocess.run(
            [str(ASK_SUBAGENT), *args],
            input=payload,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
        )

    def run_trace_json(self, state: Path, plan_id: str) -> tuple[int, dict]:
        env = {**os.environ, "FIELD_KIT_STATE": str(state)}
        res = subprocess.run(
            [str(FK_TRACE), plan_id, "--json"],
            env=env,
            capture_output=True,
            text=True,
        )
        return res.returncode, json.loads(res.stdout)

    def test_gate_post_records_fixture_spawn_with_context_and_null_spend(self):
        self.write_plan(self.state, FIXTURE_PLAN)
        res = self.run_post(self.state, json.dumps(FIXTURE), "post")
        self.assertEqual(res.returncode, 0, res.stderr)

        rc, data = self.run_trace_json(self.state, "fixture-plan")
        self.assertEqual(rc, 0)
        self.assertEqual(data["incomplete"], 0)
        self.assertEqual(data["total"]["spawns"], 1)
        self.assertEqual(data["total"]["duration_ms"], 4096)
        self.assertEqual(data["total"]["tool_calls"], 1)
        self.assertEqual(data["total"]["final_context_tokens_max"], 9313)
        self.assertIsNone(data["total"]["spend_tokens"])
        self.assertEqual(data["total"]["spend_reason"], trace_store.SPEND_REASON)

    def test_duplicate_gate_post_with_ids_keeps_one_ledger_row_and_two_counts(self):
        self.write_plan(self.state, FIXTURE_PLAN)
        raw = json.dumps(FIXTURE)
        for _ in range(2):
            res = self.run_post(self.state, raw, "post")
            self.assertEqual(res.returncode, 0, res.stderr)

        rc, data = self.run_trace_json(self.state, "fixture-plan")
        self.assertEqual(rc, 0)
        self.assertEqual(data["total"]["spawns"], 1)

        count_files = list((self.state / "counts").glob("*.json"))
        self.assertEqual(len(count_files), 1)
        counts = json.loads(count_files[0].read_text())
        self.assertEqual(counts["probe"], 2)

    def test_idless_duplicate_gate_post_gives_two_rows_and_count_two(self):
        self.write_plan(self.state, AGY_PLAN)
        raw = json.dumps(AGY_ADD)
        for _ in range(2):
            res = self.run_post(self.state, raw, "antigravity", "post")
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(res.stdout.strip(), "{}")

        rc, data = self.run_trace_json(self.state, "agy")
        self.assertEqual(rc, 2)
        self.assertEqual(data["total"]["spawns"], 2)

        count_files = list((self.state / "counts").glob("*.json"))
        self.assertEqual(len(count_files), 1)
        counts = json.loads(count_files[0].read_text())
        self.assertEqual(counts["parser"], 2)

    def test_unmatched_plan_writes_no_row_and_no_store_file(self):
        unmatched = json.loads(json.dumps(FIXTURE))
        unmatched["tool_input"]["prompt"] = "[plan:ghost/probe] hello"
        res = self.run_post(self.state, json.dumps(unmatched), "post")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertFalse((self.state / "trace.sqlite").exists())

    def test_unwritable_store_leaves_gate_output_and_state_identical(self):
        if time.time() % 1 > 0.5:
            time.sleep(0.55)

        state_ok = self.state / "ok"
        state_err = self.state / "err"
        self.write_plan(state_ok, FIXTURE_PLAN)
        self.write_plan(state_err, FIXTURE_PLAN)
        (state_err / "trace.sqlite").mkdir(parents=True)

        raw = json.dumps(FIXTURE)
        res_ok = self.run_post(state_ok, raw, "post")
        res_err = self.run_post(state_err, raw, "post")

        self.assertEqual(res_err.returncode, res_ok.returncode)
        self.assertEqual(res_err.stdout, res_ok.stdout)

        def snapshot(root: Path, sub: str) -> dict[str, bytes]:
            d = root / sub
            return {
                p.name: p.read_bytes()
                for p in sorted(d.iterdir())
                if not p.name.endswith(".lock")
            }

        self.assertEqual(snapshot(state_err, "approvals"), snapshot(state_ok, "approvals"))
        self.assertEqual(snapshot(state_err, "counts"), snapshot(state_ok, "counts"))

        trace_store.fold_pending_events(state_err)
        err_log = (state_err / "trace-errors.log").read_text().splitlines()
        self.assertEqual(len(err_log), 1)

    def test_antigravity_payload_prints_empty_json_and_writes_null_context(self):
        self.write_plan(self.state, AGY_PLAN)
        res = self.run_post(self.state, json.dumps(AGY_ADD), "antigravity", "post")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(res.stdout.strip(), "{}")

        rc, data = self.run_trace_json(self.state, "agy")
        self.assertEqual(rc, 2)
        self.assertEqual(data["total"]["spawns"], 1)
        self.assertEqual(data["incomplete"], 1)
        self.assertIsNone(data["total"]["final_context_tokens_max"])
        self.assertIsNone(data["total"]["spend_tokens"])

    def test_locked_store_prints_stdout_writes_all_six_counts_and_logs_one_error(self):
        self.write_plan(
            self.state,
            {
                "id": "inv6",
                "budget": {"spawns": 10},
                "roles": [
                    {
                        "name": "ingest",
                        "model": "flash",
                        "max": 10,
                        "write_scope": ["notes/"],
                        "deliverable": "md files",
                    }
                ],
            },
        )
        trace_store.record_spawn(
            self.state,
            plan_id="seed",
            digest="seed00",
            role={"name": "seed", "model": "haiku"},
            harness="claude",
            tool="Agent",
            entry_index=0,
            raw=json.dumps(FIXTURE),
        )
        db = trace_store.store_path(self.state)
        lock_conn = sqlite3.connect(db, isolation_level=None)
        lock_conn.execute("BEGIN EXCLUSIVE")
        self.addCleanup(lambda: (lock_conn.execute("ROLLBACK"), lock_conn.close()))

        entries = [
            {
                "TypeName": "general",
                "Role": "ingest",
                "Prompt": f"item {i} [plan:inv6/ingest]",
                "Model": "flash",
            }
            for i in range(6)
        ]
        payload = json.dumps(
            {"toolCall": {"name": "invoke_subagent", "args": {"Subagents": entries}}}
        )
        res = self.run_post(self.state, payload, "antigravity", "post", timeout=6)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(res.stdout.strip(), "{}")

        count_files = list((self.state / "counts").glob("*.json"))
        self.assertEqual(len(count_files), 1)
        counts = json.loads(count_files[0].read_text())
        self.assertEqual(counts["ingest"], 6)

        trace_store.fold_pending_events(self.state)
        err_lines = (self.state / "trace-errors.log").read_text().splitlines()
        self.assertEqual(len(err_lines), 1)

    def test_antigravity_call_mcp_tool_records_unwrapped_tool_and_non_spawn_writes_nothing(self):
        self.write_plan(
            self.state,
            {
                "id": "mcp1",
                "budget": {"spawns": 4},
                "roles": [
                    {
                        "name": "rev",
                        "agent": "reviewer",
                        "model": "claude-opus-5-5",
                        "effort": "high",
                        "max": 2,
                        "write_scope": [],
                        "deliverable": "findings",
                    }
                ],
            },
        )
        non_spawn = json.dumps(
            {
                "toolCall": {
                    "name": "call_mcp_tool",
                    "args": {
                        "ServerName": "t3-code",
                        "ToolName": "t3_thread_read",
                        "Arguments": {"threadId": "t1"},
                    },
                }
            }
        )
        res_non = self.run_post(self.state, non_spawn, "antigravity", "post")
        self.assertEqual(res_non.returncode, 0, res_non.stderr)
        self.assertEqual(res_non.stdout.strip(), "{}")
        self.assertFalse(trace_store.store_path(self.state).exists())

        spawn = json.dumps(
            {
                "toolCall": {
                    "name": "call_mcp_tool",
                    "args": {
                        "ServerName": "t3-code",
                        "ToolName": "delegate_task",
                        "Arguments": {
                            "task": "[plan:mcp1/rev]",
                            "target": {"model": "claude-opus-5-5", "options": {"effort": "high"}},
                        },
                    },
                }
            }
        )
        res_spawn = self.run_post(self.state, spawn, "antigravity", "post")
        self.assertEqual(res_spawn.returncode, 0, res_spawn.stderr)
        self.assertEqual(res_spawn.stdout.strip(), "{}")

        trace_store.fold_pending_events(self.state)
        with sqlite3.connect(trace_store.store_path(self.state)) as conn:
            rows = conn.execute("SELECT tool, null_reason FROM spawns WHERE plan_id = 'mcp1'").fetchall()
        self.assertEqual(
            rows,
            [("call_mcp_tool:delegate_task", "call_mcp_tool:delegate_task: no tool_response in antigravity payload")],
        )


if __name__ == "__main__":
    unittest.main()
