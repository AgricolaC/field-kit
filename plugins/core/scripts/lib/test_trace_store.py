"""Unit tests for plugins/core/hooks/trace_store.py."""
from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

HOOKS_DIR = Path(__file__).resolve().parents[2] / "hooks"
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
        "prompt": "[plan:fixture-plan/probe] Question: SECRET_INPUT_PROMPT_TEXT",
    },
    "tool_response": {
        "agentId": "a0fixture0000001",
        "agentType": "core:researcher",
        "status": "completed",
        "resolvedModel": "claude-opus-5-5",
        "totalTokens": 9313,
        "totalDurationMs": 4096,
        "totalToolUseCount": 1,
        "prompt": "[plan:fixture-plan/probe] Question: SECRET_RESP_PROMPT_TEXT",
        "content": [{"type": "text", "text": "SECRET_ANSWER_CONTENT_TEXT"}],
        "usage": {
            "input_tokens": 12,
            "output_tokens": 301,
            "cache_read_input_tokens": 8000,
            "cache_creation_input_tokens": 1000,
        },
    },
}

ROLE = {"name": "probe", "agent": "researcher", "model": "opus", "effort": "high"}


class TraceStoreTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name)

    def test_fixture_records_one_row_and_aggregates_match(self):
        raw = json.dumps(FIXTURE)
        trace_store.record_spawn(
            self.state,
            plan_id="fixture-plan",
            digest="abc123",
            role=ROLE,
            harness="claude",
            tool="Agent",
            entry_index=0,
            raw=raw,
        )
        report = trace_store.read_plan(self.state, "fixture-plan")
        self.assertEqual(report["plan"], "fixture-plan")
        self.assertEqual(report["incomplete"], 0)
        self.assertEqual(report["errors"], 0)
        self.assertEqual(len(report["roles"]), 1)

        role_row = report["roles"][0]
        self.assertEqual(role_row["role"], "probe")
        self.assertEqual(role_row["spawns"], 1)
        self.assertEqual(role_row["resolved_models"], ["claude-opus-5-5"])
        self.assertEqual(role_row["duration_ms"], 4096)
        self.assertEqual(role_row["tool_calls"], 1)
        self.assertEqual(role_row["final_context_tokens_max"], 9313)
        self.assertIsNone(role_row["spend_tokens"])
        self.assertEqual(role_row["spend_reason"], trace_store.SPEND_REASON)
        self.assertEqual(role_row["incomplete"], 0)
        for old_key in (
            "input_tokens",
            "output_tokens",
            "cache_read_tokens",
            "cache_creation_tokens",
            "total_tokens",
        ):
            self.assertNotIn(old_key, role_row)
            self.assertNotIn(old_key, report["total"])

        self.assertEqual(report["total"]["spawns"], 1)
        self.assertEqual(report["total"]["duration_ms"], 4096)
        self.assertEqual(report["total"]["tool_calls"], 1)
        self.assertEqual(report["total"]["final_context_tokens_max"], 9313)
        self.assertIsNone(report["total"]["spend_tokens"])

        with sqlite3.connect(trace_store.store_path(self.state)) as conn:
            row = conn.execute(
                """
                SELECT last_input_tokens, last_output_tokens,
                       last_cache_read_tokens, last_cache_creation_tokens,
                       final_context_tokens
                FROM spawns
                """
            ).fetchone()
        self.assertEqual(row, (12, 301, 8000, 1000, 9313))

    def test_duplicate_payload_with_ids_records_once(self):
        raw = json.dumps(FIXTURE)
        for count in (1, 2):
            trace_store.record_spawn(
                self.state,
                plan_id="fixture-plan",
                digest="abc123",
                role=ROLE,
                harness="claude",
                tool="Agent",
                entry_index=0,
                raw=raw,
                role_count=count,
            )
        report = trace_store.read_plan(self.state, "fixture-plan")
        self.assertEqual(report["roles"][0]["spawns"], 1)
        self.assertEqual(report["total"]["spawns"], 1)

    def test_missing_tool_response_records_null_sums_and_reason_naming_tool(self):
        payload = {
            "hook_event_name": "PostToolUse",
            "tool_name": "mcp__t3-code__delegate_task",
            "session_id": "11111111-2222-3333-4444-555555555555",
            "tool_use_id": "toolu_no_resp",
            "tool_input": {"task": "[plan:fixture-plan/probe]"},
        }
        trace_store.record_spawn(
            self.state,
            plan_id="fixture-plan",
            digest="abc123",
            role=ROLE,
            harness="claude",
            tool="mcp__t3-code__delegate_task",
            entry_index=0,
            raw=json.dumps(payload),
        )
        report = trace_store.read_plan(self.state, "fixture-plan")
        self.assertEqual(report["incomplete"], 1)
        role_row = report["roles"][0]
        self.assertEqual(role_row["spawns"], 1)
        self.assertEqual(role_row["incomplete"], 1)
        self.assertIsNone(role_row["duration_ms"])
        self.assertIsNone(role_row["tool_calls"])
        self.assertIsNone(role_row["final_context_tokens_max"])
        self.assertIsNone(role_row["spend_tokens"])
        self.assertEqual(role_row["resolved_models"], [])

        with sqlite3.connect(trace_store.store_path(self.state)) as conn:
            reason = conn.execute("SELECT null_reason FROM spawns").fetchone()[0]
        self.assertIsNotNone(reason)
        self.assertIn("mcp__t3-code__delegate_task", reason)

    def test_non_object_tool_response_names_type_in_null_reason(self):
        payload = {
            "hook_event_name": "PostToolUse",
            "tool_name": "mcp__t3-code__t3_thread_launch",
            "session_id": "11111111-2222-3333-4444-555555555555",
            "tool_use_id": "toolu_str_resp",
            "tool_response": "launched thread 42",
        }
        trace_store.record_spawn(
            self.state,
            plan_id="fixture-plan",
            digest="abc123",
            role=ROLE,
            harness="claude",
            tool="mcp__t3-code__t3_thread_launch",
            entry_index=0,
            raw=json.dumps(payload),
        )
        with sqlite3.connect(trace_store.store_path(self.state)) as conn:
            reason = conn.execute("SELECT null_reason FROM spawns").fetchone()[0]
        self.assertIsNotNone(reason)
        self.assertIn("mcp__t3-code__t3_thread_launch", reason)
        self.assertIn("str", reason)
        self.assertNotIn("no tool_response", reason)

    def test_missing_session_id_uses_plan_digest_role_and_ordinal(self):
        payload = json.loads(json.dumps(FIXTURE))
        del payload["session_id"]
        raw = json.dumps(payload)
        for _ in range(2):
            trace_store.record_spawn(
                self.state,
                plan_id="fixture-plan",
                digest="abc123",
                role=ROLE,
                harness="claude",
                tool="Agent",
                entry_index=0,
                raw=raw,
                role_count=1,
            )
        report = trace_store.read_plan(self.state, "fixture-plan")
        self.assertEqual(report["total"]["spawns"], 1)

        trace_store.record_spawn(
            self.state,
            plan_id="fixture-plan",
            digest="abc123",
            role=ROLE,
            harness="claude",
            tool="Agent",
            entry_index=0,
            raw=raw,
            role_count=2,
        )
        report = trace_store.read_plan(self.state, "fixture-plan")
        self.assertEqual(report["total"]["spawns"], 2)

    def test_newer_schema_version_raises_from_both_entry_points(self):
        db = trace_store.store_path(self.state)
        db.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(db) as conn:
            conn.execute(f"PRAGMA user_version = {trace_store.SCHEMA_VERSION + 1}")
        with self.assertRaises(trace_store.StoreVersionError):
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
        with self.assertRaises(trace_store.StoreVersionError):
            trace_store.read_plan(self.state, "fixture-plan")

    def test_read_plan_with_no_rows_returns_zero_roles(self):
        report = trace_store.read_plan(self.state, "unknown-plan")
        self.assertEqual(report["plan"], "unknown-plan")
        self.assertEqual(report["roles"], [])
        self.assertEqual(report["incomplete"], 0)
        self.assertEqual(report["total"]["spawns"], 0)
        self.assertIsNone(report["total"]["duration_ms"])
        self.assertIsNone(report["total"]["tool_calls"])
        self.assertIsNone(report["total"]["final_context_tokens_max"])
        self.assertIsNone(report["total"]["spend_tokens"])

    def test_log_error_on_unwritable_directory_never_raises(self):
        blocked = self.state / "not_a_dir"
        blocked.write_text("file")
        trace_store.log_error(blocked, "something failed")

    def test_log_error_counts_in_read_plan(self):
        trace_store.log_error(self.state, "boom one")
        trace_store.log_error(self.state, "boom two\nwith newline")
        report = trace_store.read_plan(self.state, "empty-plan")
        self.assertEqual(report["errors"], 2)

    def test_prompt_and_content_never_appear_in_store_bytes(self):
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
        raw_bytes = trace_store.store_path(self.state).read_bytes()
        for secret in (
            b"SECRET_INPUT_PROMPT_TEXT",
            b"SECRET_RESP_PROMPT_TEXT",
            b"SECRET_ANSWER_CONTENT_TEXT",
        ):
            self.assertNotIn(secret, raw_bytes)

    def test_non_string_effort_stored_as_compact_json(self):
        payload = json.loads(json.dumps(FIXTURE))
        payload["effort"] = {"level": "high", "budget": 2}
        trace_store.record_spawn(
            self.state,
            plan_id="fixture-plan",
            digest="abc123",
            role=ROLE,
            harness="claude",
            tool="Agent",
            entry_index=0,
            raw=json.dumps(payload),
        )
        with sqlite3.connect(trace_store.store_path(self.state)) as conn:
            effort = conn.execute("SELECT effort FROM spawns").fetchone()[0]
        self.assertEqual(effort, '{"level":"high","budget":2}')

    def test_mixed_rows_and_max_final_context_tokens(self):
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
        larger = json.loads(json.dumps(FIXTURE))
        larger["tool_use_id"] = "toolu_fixture02"
        larger["tool_response"]["totalTokens"] = 12500
        larger["tool_response"]["totalDurationMs"] = 1004
        larger["tool_response"]["totalToolUseCount"] = 3
        trace_store.record_spawn(
            self.state,
            plan_id="fixture-plan",
            digest="abc123",
            role=ROLE,
            harness="claude",
            tool="Agent",
            entry_index=0,
            raw=json.dumps(larger),
        )
        no_resp = {
            "hook_event_name": "PostToolUse",
            "tool_name": "Agent",
            "session_id": "11111111-2222-3333-4444-555555555555",
            "tool_use_id": "toolu_fixture03",
        }
        trace_store.record_spawn(
            self.state,
            plan_id="fixture-plan",
            digest="abc123",
            role=ROLE,
            harness="claude",
            tool="Agent",
            entry_index=0,
            raw=json.dumps(no_resp),
        )
        report = trace_store.read_plan(self.state, "fixture-plan")
        self.assertEqual(report["incomplete"], 1)
        role_row = report["roles"][0]
        self.assertEqual(role_row["spawns"], 3)
        self.assertEqual(role_row["incomplete"], 1)
        self.assertEqual(role_row["duration_ms"], 5100)
        self.assertEqual(role_row["tool_calls"], 4)
        self.assertEqual(role_row["final_context_tokens_max"], 12500)
        self.assertIsNone(role_row["spend_tokens"])

    def test_spend_tokens_is_null_with_reason_and_does_not_mark_incomplete(self):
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
        report = trace_store.read_plan(self.state, "fixture-plan")
        self.assertEqual(report["incomplete"], 0)
        self.assertIsNone(report["roles"][0]["spend_tokens"])
        self.assertEqual(report["roles"][0]["spend_reason"], trace_store.SPEND_REASON)
        self.assertIsNone(report["total"]["spend_tokens"])
        self.assertEqual(report["total"]["spend_reason"], trace_store.SPEND_REASON)

    def test_ordinal_key_collision_is_skipped_and_logged(self):
        payload = json.loads(json.dumps(FIXTURE))
        del payload["session_id"]
        del payload["tool_use_id"]
        raw = json.dumps(payload)
        for _ in range(2):
            trace_store.record_spawn(
                self.state,
                plan_id="fixture-plan",
                digest="abc123",
                role=ROLE,
                harness="antigravity",
                tool="swarm",
                entry_index=0,
                raw=raw,
                role_count=1,
            )
        report = trace_store.read_plan(self.state, "fixture-plan")
        self.assertEqual(report["total"]["spawns"], 1)
        self.assertEqual(report["errors"], 1)
        line = trace_store.error_log_path(self.state).read_text()
        self.assertIn("fixture-plan", line)
        self.assertIn("probe", line)
        self.assertIn("count 1", line)

    def test_repeated_payload_with_ids_is_idempotent_without_a_log_line(self):
        for _ in range(2):
            trace_store.record_spawn(
                self.state,
                plan_id="fixture-plan",
                digest="abc123",
                role=ROLE,
                harness="claude",
                tool="Agent",
                entry_index=0,
                raw=json.dumps(FIXTURE),
                role_count=1,
            )
        report = trace_store.read_plan(self.state, "fixture-plan")
        self.assertEqual(report["total"]["spawns"], 1)
        self.assertEqual(report["errors"], 0)

    def test_payload_without_ids_needs_role_count(self):
        payload = json.loads(json.dumps(FIXTURE))
        del payload["tool_use_id"]
        with self.assertRaises(ValueError):
            trace_store.record_spawn(
                self.state,
                plan_id="fixture-plan",
                digest="abc123",
                role=ROLE,
                harness="claude",
                tool="Agent",
                entry_index=0,
                raw=json.dumps(payload),
            )
        self.assertEqual(trace_store.read_plan(self.state, "fixture-plan")["roles"], [])


if __name__ == "__main__":
    unittest.main()
