#!/usr/bin/env python3
"""test_mcp_server.py —— Unit test suite for VaultMcpService and JSON-RPC stdio protocol."""

import io
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import mcp_server


class TestMcpProtocol(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.vault_path = Path(self.tmp.name)
        (self.vault_path / ".obsidian").mkdir()
        (self.vault_path / ".understory").mkdir()
        self.service = mcp_server.VaultMcpService(vault_path=self.vault_path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_initialize_handshake(self):
        req = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": "2024-11-05"}
        }
        resp = mcp_server.handle_jsonrpc(self.service, req)
        self.assertEqual(resp["id"], 1)
        self.assertEqual(resp["result"]["protocolVersion"], "2024-11-05")
        self.assertEqual(resp["result"]["serverInfo"]["name"], "field-kit-vault")

    def test_tools_list(self):
        req = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/list",
            "params": {}
        }
        resp = mcp_server.handle_jsonrpc(self.service, req)
        self.assertEqual(resp["id"], 2)
        tool_names = [t["name"] for t in resp["result"]["tools"]]
        self.assertIn("vault_search", tool_names)
        self.assertIn("vault_get_concept", tool_names)
        self.assertIn("vault_query_principles", tool_names)
        self.assertIn("vault_health_summary", tool_names)

    def test_unknown_method(self):
        req = {
            "jsonrpc": "2.0",
            "id": 99,
            "method": "non_existent_method",
            "params": {}
        }
        resp = mcp_server.handle_jsonrpc(self.service, req)
        self.assertIn("error", resp)
        self.assertEqual(resp["error"]["code"], -32601)

    def test_notification_returns_none(self):
        req = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized"
        }
        resp = mcp_server.handle_jsonrpc(self.service, req)
        self.assertIsNone(resp)

    def test_malformed_top_k_does_not_crash(self):
        req = {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "vault_query_principles",
                "arguments": {"query": "fail closed", "top_k": "not_an_int"}
            }
        }
        resp = mcp_server.handle_jsonrpc(self.service, req)
        self.assertEqual(resp["id"], 3)
        self.assertIn("result", resp)

    def test_is_error_flag_returned_on_failure(self):
        req = {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "vault_get_concept",
                "arguments": {"title": "NonExistentConceptNote"}
            }
        }
        resp = mcp_server.handle_jsonrpc(self.service, req)
        self.assertEqual(resp["id"], 4)
        self.assertTrue(resp["result"].get("isError"))


class TestMcpServiceOperations(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.vault_path = Path(self.tmp.name)
        (self.vault_path / ".obsidian").mkdir()
        (self.vault_path / ".understory").mkdir()
        (self.vault_path / "20_Concepts").mkdir()
        self.service = mcp_server.VaultMcpService(vault_path=self.vault_path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_get_concept_success(self):
        concept_file = self.vault_path / "20_Concepts" / "Bayesian Inference.md"
        concept_file.write_text("""---
title: Bayesian Inference
tags: [math, probability]
---
# Bayesian Inference

Inference updating prior beliefs using evidence via [[Bayes Theorem]] and [[Likelihood Ratio|LR]].
""", encoding="utf-8")

        res = self.service.get_concept("Bayesian Inference")
        self.assertEqual(res["title"], "Bayesian Inference")
        self.assertEqual(res["path"], "20_Concepts/Bayesian Inference.md")
        self.assertIn("Bayes Theorem", res["links"])
        self.assertIn("Likelihood Ratio", res["links"])
        self.assertIn("Inference updating prior beliefs", res["content"])

    def test_get_concept_not_found(self):
        res = self.service.get_concept("NonExistent")
        self.assertIn("error", res)

    def test_get_concept_wildcard_rejected(self):
        res = self.service.get_concept("*")
        self.assertIn("error", res)
        self.assertIn("forbidden", res["error"])

    def test_query_principles(self):
        db_path = self.vault_path / ".understory" / "principles.sqlite"
        conn = sqlite3.connect(db_path)
        conn.execute("""
            CREATE TABLE principles (
                id INTEGER PRIMARY KEY,
                doc_path TEXT,
                doc_title TEXT,
                type TEXT,
                content TEXT,
                scope TEXT,
                deleted_at TEXT
            )
        """)
        conn.execute("""
            INSERT INTO principles VALUES (
                1, '20_Concepts/Architecture.md', 'Architecture', 'principle',
                'Always fail closed on unverified network calls', 'project', NULL
            )
        """)
        conn.commit()
        conn.close()

        res = self.service.query_principles("fail closed")
        self.assertEqual(res["count"], 1)
        self.assertEqual(res["principles"][0]["id"], 1)
        self.assertIn("fail closed", res["principles"][0]["content"])

    def test_query_principles_escapes_wildcard(self):
        db_path = self.vault_path / ".understory" / "principles.sqlite"
        conn = sqlite3.connect(db_path)
        conn.execute("""
            CREATE TABLE principles (
                id INTEGER PRIMARY KEY,
                doc_path TEXT,
                doc_title TEXT,
                type TEXT,
                content TEXT,
                scope TEXT,
                deleted_at TEXT
            )
        """)
        conn.execute("""
            INSERT INTO principles VALUES (
                1, '20_Concepts/Architecture.md', 'Architecture', 'principle',
                'Always fail closed', 'project', NULL
            )
        """)
        conn.commit()
        conn.close()

        # Querying "%" should not match unless there's a literal "%"
        res = self.service.query_principles("%")
        self.assertEqual(res["count"], 0)

    def test_health_summary(self):
        conflicts_file = self.vault_path / ".understory" / "conflicts.json"
        conflicts_file.write_text(json.dumps({
            "issues": [
                {"id": "c1", "type": "dead_link", "severity": "high"},
                {"id": "c2", "type": "orphan_note", "severity": "low"}
            ]
        }))

        res = self.service.health_summary()
        self.assertEqual(res["status"], "issues_found")
        self.assertEqual(res["total_issues"], 2)
        self.assertEqual(res["severity"]["high"], 1)
        self.assertEqual(res["severity"]["low"], 1)
        self.assertIn("issues", res)

    def test_health_summary_missing_conflicts_file(self):
        # Conflicts file does not exist
        conflicts_file = self.vault_path / ".understory" / "conflicts.json"
        if conflicts_file.exists():
            conflicts_file.unlink()

        res = self.service.health_summary()
        self.assertEqual(res, {"status": "clean", "total_issues": 0, "issues": []})

    def test_health_summary_empty_issues(self):
        conflicts_file = self.vault_path / ".understory" / "conflicts.json"
        conflicts_file.write_text(json.dumps({"issues": []}))

        res = self.service.health_summary()
        self.assertEqual(res["status"], "clean")
        self.assertEqual(res["total_issues"], 0)
        self.assertEqual(res["issues"], [])

    def test_health_summary_structured_severities(self):
        conflicts_file = self.vault_path / ".understory" / "conflicts.json"
        conflicts_file.write_text(json.dumps({
            "issues": [
                {"id": "c1", "type": "dead_link", "severity": "high"},
                {"id": "c2", "type": "duplicate_principle", "severity": "high"},
                {"id": "c3", "type": "expired_claim", "severity": "medium"},
                {"id": "c4", "type": "orphan_page", "severity": "low"},
                {"id": "c5", "type": "inconsistent_term", "severity": "low"},
                {"id": "c6", "type": "orphan_page", "severity": "low"},
            ]
        }))

        res = self.service.health_summary()
        self.assertEqual(res["status"], "issues_found")
        self.assertEqual(res["total_issues"], 6)
        self.assertEqual(res["severity"]["high"], 2)
        self.assertEqual(res["severity"]["medium"], 1)
        self.assertEqual(res["severity"]["low"], 3)
        self.assertEqual(len(res["issues"]), 5)  # Capped at top 5

    def test_get_concept_extracts_links_via_vault_note(self):
        concept_file = self.vault_path / "20_Concepts" / "Distributed Systems.md"
        concept_file.write_text("""---
title: Distributed Systems
tags: [systems, distributed]
---
# Distributed Systems

See [[Consensus Protocols#Raft|Raft Consensus]] for leader election.
Refer to [[CAP Theorem]] for tradeoffs and [[#Local Heading]] for details.
Also see [[Byzantine Fault Tolerance]].
""", encoding="utf-8")

        res = self.service.get_concept("Distributed Systems")
        self.assertEqual(res["title"], "Distributed Systems")
        self.assertEqual(res["path"], "20_Concepts/Distributed Systems.md")
        self.assertIn("Consensus Protocols", res["links"])
        self.assertIn("CAP Theorem", res["links"])
        self.assertIn("Byzantine Fault Tolerance", res["links"])
        # #Local Heading must be excluded
        self.assertNotIn("Local Heading", res["links"])
        self.assertNotIn("#Local Heading", res["links"])
        # Section anchor on link must be stripped by normalization
        self.assertNotIn("Consensus Protocols#Raft", res["links"])
        self.assertIn("See [[Consensus Protocols#Raft|Raft Consensus]]", res["content"])
        self.assertGreater(res["bytes"], 0)

    def test_get_concept_nested_subdirectory(self):
        nested_dir = self.vault_path / "20_Concepts" / "CS"
        nested_dir.mkdir(parents=True, exist_ok=True)
        note_file = nested_dir / "Eventual Consistency.md"
        note_file.write_text("""---
title: Eventual Consistency
tags: [distributed, databases]
---
# Eventual Consistency

A consistency model used in [[Dynamo]] and [[Cassandra]].
""", encoding="utf-8")

        res = self.service.get_concept("Eventual Consistency")
        self.assertEqual(res["title"], "Eventual Consistency")
        self.assertEqual(res["path"], "20_Concepts/CS/Eventual Consistency.md")
        self.assertEqual(res["links"], ["Dynamo", "Cassandra"])
        self.assertIn("A consistency model used in [[Dynamo]]", res["content"])

    def test_health_summary_with_lint_report_payload(self):
        conflicts_file = self.vault_path / ".understory" / "conflicts.json"
        conflicts_file.write_text(json.dumps({
            "scan_id": "lint-20260915-120000",
            "scan_time": "2026-09-15T12:00:00+02:00",
            "vault_path": str(self.vault_path),
            "total_docs_scanned": 15,
            "total_principles_scanned": 30,
            "summary": {
                "high": 1,
                "medium": 1,
                "low": 0,
                "resolved": 1,
                "ignored": 0,
                "auto_fixed": 0,
                "open_total": 2,
                "total": 3
            },
            "issues": [
                {"id": "issue-1", "type": "dead_link", "severity": "high", "status": "open"},
                {"id": "issue-2", "type": "expired_claim", "severity": "medium", "status": "open"},
                {"id": "issue-3", "type": "orphan_page", "severity": "low", "status": "resolved"}
            ]
        }))

        res = self.service.health_summary()
        self.assertEqual(res["status"], "issues_found")
        self.assertEqual(res["total_issues"], 3)
        self.assertEqual(res["severity"]["high"], 1)
        self.assertEqual(res["severity"]["medium"], 1)
        self.assertEqual(res["severity"]["low"], 0)  # issue-3 is resolved, not open
        self.assertEqual(len(res["issues"]), 3)

    def test_stdio_loop_integration(self):
        lines = [
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "vault_health_summary", "arguments": {}}})
        ]
        stdin = io.StringIO("\n".join(lines) + "\n")
        stdout = io.StringIO()

        mcp_server.run_stdio_server(vault_path=self.vault_path, stdin=stdin, stdout=stdout)

        output_lines = [l.strip() for l in stdout.getvalue().split("\n") if l.strip()]
        self.assertEqual(len(output_lines), 2)
        resp1 = json.loads(output_lines[0])
        resp2 = json.loads(output_lines[1])
        self.assertEqual(resp1["id"], 1)
        self.assertEqual(resp2["id"], 2)
        self.assertIn("content", resp2["result"])


if __name__ == "__main__":
    unittest.main()
