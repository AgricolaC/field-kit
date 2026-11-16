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


if __name__ == "__main__":
    unittest.main()
