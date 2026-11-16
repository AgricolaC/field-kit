"""Contract tests for bin/fk-trace and the subagent_gate -> trace_store seam."""
from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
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

    def run_trace(self, *args: str, use_env: bool = True) -> subprocess.CompletedProcess[str]:
        env = self.env if use_env else {k: v for k, v in os.environ.items() if k != "FIELD_KIT_STATE"}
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
        self.assertEqual(data["total"]["input_tokens"], 12)
        self.assertEqual(data["total"]["output_tokens"], 301)
        self.assertEqual(data["total"]["cache_read_tokens"], 8000)
        self.assertEqual(data["total"]["cache_creation_tokens"], 1000)
        self.assertEqual(data["total"]["total_tokens"], 9313)
        self.assertEqual(data["total"]["duration_ms"], 4096)

    def test_text_output_and_state_flag(self):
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
        res = self.run_trace("fixture-plan", "--state", str(self.state), use_env=False)
        self.assertEqual(res.returncode, 0, res.stderr)
        lines = res.stdout.strip().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn("probe", lines[0])
        self.assertIn("total", lines[1])
        self.assertIn("9313", lines[1])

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

    def test_missing_store_exits_1_with_prefixed_stderr(self):
        res = self.run_trace("fixture-plan")
        self.assertEqual(res.returncode, 1)
        err_lines = res.stderr.strip().splitlines()
        self.assertEqual(len(err_lines), 1)
        self.assertTrue(err_lines[0].startswith("fk-trace:"), res.stderr)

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

    def test_unreadable_store_exits_1_with_prefixed_stderr(self):
        db = trace_store.store_path(self.state)
        db.parent.mkdir(parents=True, exist_ok=True)
        db.write_bytes(b"not a sqlite database")
        res = self.run_trace("fixture-plan")
        self.assertEqual(res.returncode, 1)
        err_lines = res.stderr.strip().splitlines()
        self.assertEqual(len(err_lines), 1)
        self.assertTrue(err_lines[0].startswith("fk-trace:"), res.stderr)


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

    def run_post(self, state: Path, payload: str, *args: str) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, "FIELD_KIT_STATE": str(state)}
        return subprocess.run(
            [str(ASK_SUBAGENT), *args],
            input=payload,
            env=env,
            capture_output=True,
            text=True,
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

    def test_gate_post_records_fixture_spawn_with_tokens(self):
        self.write_plan(self.state, FIXTURE_PLAN)
        res = self.run_post(self.state, json.dumps(FIXTURE), "post")
        self.assertEqual(res.returncode, 0, res.stderr)

        rc, data = self.run_trace_json(self.state, "fixture-plan")
        self.assertEqual(rc, 0)
        self.assertEqual(data["total"]["spawns"], 1)
        self.assertEqual(data["total"]["input_tokens"], 12)
        self.assertEqual(data["total"]["output_tokens"], 301)
        self.assertEqual(data["total"]["cache_read_tokens"], 8000)
        self.assertEqual(data["total"]["cache_creation_tokens"], 1000)
        self.assertEqual(data["total"]["total_tokens"], 9313)
        self.assertEqual(data["total"]["duration_ms"], 4096)

    def test_duplicate_gate_post_keeps_one_ledger_row_and_two_counts(self):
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

    def test_unmatched_plan_writes_no_row_and_no_store_file(self):
        unmatched = json.loads(json.dumps(FIXTURE))
        unmatched["tool_input"]["prompt"] = "[plan:ghost/probe] hello"
        res = self.run_post(self.state, json.dumps(unmatched), "post")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertFalse((self.state / "trace.sqlite").exists())

    def test_unwritable_store_leaves_gate_output_and_state_identical(self):
        import time

        # Align away from a second boundary so approval timestamps match cleanly.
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

        err_log = (state_err / "trace-errors.log").read_text().splitlines()
        self.assertEqual(len(err_log), 1)

    def test_antigravity_payload_prints_empty_json_and_writes_null_tokens(self):
        self.write_plan(self.state, AGY_PLAN)
        res = self.run_post(self.state, json.dumps(AGY_ADD), "antigravity", "post")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(res.stdout.strip(), "{}")

        rc, data = self.run_trace_json(self.state, "agy")
        self.assertEqual(rc, 2)
        self.assertEqual(data["total"]["spawns"], 1)
        self.assertEqual(data["incomplete"], 1)
        self.assertIsNone(data["total"]["total_tokens"])


if __name__ == "__main__":
    unittest.main()
