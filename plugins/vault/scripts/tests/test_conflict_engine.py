#!/usr/bin/env python3
"""
test_conflict_engine.py —— Comprehensive suite for deepened vault conflict & linting engine.

Covers:
  - Issue, LintSummary, and LintReport type contracts and immutability
  - Pure conflict detection algorithms (expired claims, orphans, dead links, duplicate principles, inconsistent terms)
  - Ledger reconciliation, scan scope enforcement (full vs incremental), and vanished source handling
  - Severity escalation dynamics (>=3 detections over >7 days)
  - Retention pruning (30-day cutoff for resolved issues)
  - Auto-fix wikilink repairs and in-place document mutation
  - Markdown dashboard rendering (.understory/conflicts.md)
  - End-to-end lint_vault() pipeline and vault_cli.py lint invocation
"""

import json
import sqlite3
import subprocess
import sys
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS_DIR))

import graphify_common as gc
from lint import (
    REASON_DOC_GONE,
    REASON_NOT_REDETECTED,
    REASON_PRINCIPLE_GONE,
    Issue,
    LintReport,
    LintSummary,
    ScanScope,
    VaultState,
    _build_summary,
    _carry_forward,
    _detect_duplicate_principles,
    _detect_expired_claims,
    _detect_inconsistent_terms,
    _detect_orphans_and_deadlinks,
    _first_seen,
    _prune_issues,
    _record,
    _repair_broken_links,
    lint_vault,
)

NOW = "2026-09-06T10:00:00+02:00"
TODAY = date(2026, 9, 6)


def make_issue(iid="C-1", itype="dead_link", doc="A.md", severity="medium", status="open", **extra) -> Issue:
    data = {
        "id": iid,
        "type": itype,
        "doc": doc,
        "severity": severity,
        "status": status,
    }
    data.update(extra)
    return Issue.from_dict(data)


def make_vault_state(*docs, principle_ids=(1, 2)) -> VaultState:
    doc_set = frozenset(docs or {"A.md", "B.md"})
    return VaultState(docs=doc_set, principle_ids=frozenset(principle_ids))


class TestDataContracts(unittest.TestCase):
    def test_issue_immutability(self):
        issue = make_issue(iid="C-TEST", severity="low")
        with self.assertRaises(Exception):
            issue.severity = "high"  # FrozenInstanceError

    def test_issue_serialization_roundtrip(self):
        issue = make_issue(
            iid="C-100",
            itype="duplicate_principle",
            doc_a="A.md",
            doc_b="B.md",
            severity="low",
            status="open",
            variants=["term_a", "term_b"],
        )
        d = issue.to_dict()
        self.assertEqual(d["id"], "C-100")
        self.assertEqual(d["variants"], ["term_a", "term_b"])
        restored = Issue.from_dict(d)
        self.assertEqual(restored.id, issue.id)
        self.assertEqual(restored.variants, ("term_a", "term_b"))

    def test_issue_mapping_access(self):
        issue = make_issue(iid="C-MAP", severity="high", status="open")
        self.assertEqual(issue["id"], "C-MAP")
        self.assertEqual(issue["severity"], "high")
        self.assertEqual(issue.get("doc"), "A.md")
        self.assertEqual(issue.get("nonexistent", "fallback"), "fallback")

    def test_lint_report_contracts(self):
        summary = LintSummary(high=1, medium=2, low=3, resolved=0, ignored=0, auto_fixed=0, open_total=6, total=6)
        report = LintReport(
            scan_id="lint-test",
            scan_time=NOW,
            vault_path="/test/vault",
            total_docs_scanned=2,
            total_principles_scanned=5,
            summary=summary,
            issues=[make_issue()],
        )
        self.assertEqual(report.status, "ok")
        self.assertEqual(report["status"], "ok")
        self.assertIn("summary", report)
        self.assertNotIn("llm_available", report)
        d = report.to_dict()
        self.assertEqual(d["scan_id"], "lint-test")
        self.assertEqual(d["summary"]["open_total"], 6)


class TestFirstDetection(unittest.TestCase):
    def test_new_issue_opens_with_count_one(self):
        ledger = _record([], [make_issue()], ScanScope.full(), make_vault_state(), NOW, TODAY)
        self.assertEqual(len(ledger), 1)
        only = ledger[0]
        self.assertEqual(only.status, "open")
        self.assertEqual(only.detected_count, 1)
        self.assertEqual(only.first_detected, NOW)
        self.assertEqual(only.last_detected, NOW)


class TestRedetectionAndEscalation(unittest.TestCase):
    def test_count_increments_and_history_survives(self):
        old = make_issue(first_detected="2026-09-01T10:00:00+02:00", detected_count=2, status="open")
        ledger = _record([old], [make_issue()], ScanScope.full(), make_vault_state(), NOW, TODAY)
        only = ledger[0]
        self.assertEqual(only.detected_count, 3)
        self.assertEqual(only.first_detected, "2026-09-01T10:00:00+02:00")
        self.assertEqual(only.last_detected, NOW)

    def test_escalates_after_three_detections_over_seven_days(self):
        old = make_issue(first_detected="2026-08-01T10:00:00+02:00", detected_count=2, status="open", severity="medium")
        ledger = _record([old], [make_issue(severity="medium")], ScanScope.full(), make_vault_state(), NOW, TODAY)
        self.assertEqual(ledger[0].severity, "high")

    def test_does_not_escalate_before_seven_days(self):
        old = make_issue(first_detected="2026-09-04T10:00:00+02:00", detected_count=5, status="open", severity="medium")
        ledger = _record([old], [make_issue(severity="medium")], ScanScope.full(), make_vault_state(), NOW, TODAY)
        self.assertEqual(ledger[0].severity, "medium")

    def test_resolved_issue_reopens_on_redetection(self):
        old = make_issue(
            first_detected="2026-09-01T10:00:00+02:00",
            detected_count=2,
            status="resolved",
            resolved_at="2026-09-02T10:00:00+02:00",
            resolution="prior fix",
        )
        ledger = _record([old], [make_issue()], ScanScope.full(), make_vault_state(), NOW, TODAY)
        only = ledger[0]
        self.assertEqual(only.status, "open")
        self.assertIsNone(only.resolved_at)
        self.assertIsNone(only.resolution)
        self.assertEqual(only.detected_count, 3)

    def test_ignored_issues_keep_their_severity(self):
        old = make_issue(status="ignored", severity="low", first_detected="2026-08-01T10:00:00+02:00", detected_count=9)
        ledger = _record([old], [make_issue(severity="high")], ScanScope.full(), make_vault_state(), NOW, TODAY)
        self.assertEqual(ledger[0].severity, "low")
        self.assertEqual(ledger[0].status, "ignored")


class TestScopeGovernsResolution(unittest.TestCase):
    def test_full_scan_resolves_what_it_no_longer_sees(self):
        ledger = _record([make_issue(status="open")], [], ScanScope.full(), make_vault_state(), NOW, TODAY)
        self.assertEqual(ledger[0].status, "resolved")
        self.assertEqual(ledger[0].resolution, REASON_NOT_REDETECTED)

    def test_incremental_scan_leaves_other_documents_alone(self):
        old = make_issue(doc="B.md", itype="expired_claim", status="open")
        scope = ScanScope.incremental("A.md", ["expired_claim"])
        ledger = _record([old], [], scope, make_vault_state(), NOW, TODAY)
        self.assertEqual(ledger[0].status, "open")

    def test_incremental_scan_leaves_untouched_types_alone(self):
        old = make_issue(doc="A.md", itype="dead_link", status="open")
        scope = ScanScope.incremental("A.md", ["expired_claim"])
        ledger = _record([old], [], scope, make_vault_state(), NOW, TODAY)
        self.assertEqual(ledger[0].status, "open")

    def test_incremental_scan_does_resolve_inside_its_own_scope(self):
        old = make_issue(doc="A.md", itype="expired_claim", status="open")
        scope = ScanScope.incremental("A.md", ["expired_claim"])
        ledger = _record([old], [], scope, make_vault_state(), NOW, TODAY)
        self.assertEqual(ledger[0].status, "resolved")

    def test_with_types_widens_an_incremental_scope_only(self):
        scope = ScanScope.incremental("A.md", ["expired_claim"]).with_types(["dead_link"])
        self.assertTrue(scope.covers(make_issue(doc="A.md", itype="dead_link")))
        self.assertIsNone(ScanScope.full().with_types(["x"]).types)


class TestVanishedSources(unittest.TestCase):
    def test_missing_document_resolves_regardless_of_scope(self):
        old = make_issue(doc="Gone.md", itype="dead_link", status="open")
        scope = ScanScope.incremental("A.md", ["expired_claim"])
        ledger = _record([old], [], scope, make_vault_state("A.md", "B.md"), NOW, TODAY)
        self.assertEqual(ledger[0].status, "resolved")
        self.assertEqual(ledger[0].resolution, REASON_DOC_GONE)

    def test_missing_principle_resolves(self):
        old = make_issue(principle_id=99, status="open")
        ledger = _record([old], [], ScanScope.full(), make_vault_state(), NOW, TODAY)
        self.assertEqual(ledger[0].resolution, REASON_PRINCIPLE_GONE)

    def test_terminal_states_are_never_reopened_without_detection(self):
        old = make_issue(status="resolved", resolved_at=NOW, resolution="by hand")
        ledger = _record([old], [], ScanScope.full(), make_vault_state(), NOW, TODAY)
        self.assertEqual(ledger[0].resolution, "by hand")


class TestRetentionPruning(unittest.TestCase):
    def test_pruning_drops_old_resolved_and_keeps_open(self):
        issues = [
            make_issue(iid="C-1", status="resolved", resolved_at="2020-01-01T00:00:00+00:00"),
            make_issue(iid="C-2", status="open"),
            make_issue(iid="C-3", status="resolved", resolved_at=(datetime.now().astimezone() - timedelta(days=5)).isoformat()),
        ]
        kept = {i.id for i in _prune_issues(issues, today=TODAY)}
        self.assertEqual(kept, {"C-2", "C-3"})

    def test_build_summary_aggregation(self):
        issues = [
            make_issue(iid="C-1", severity="high", status="open"),
            make_issue(iid="C-2", severity="high", status="resolved"),
            make_issue(iid="C-3", severity="low", status="open"),
            make_issue(iid="C-4", severity="medium", status="ignored"),
            make_issue(iid="C-5", severity="low", status="open", auto_fixed=True),
        ]
        s = _build_summary(issues)
        self.assertEqual(s.high, 1)
        self.assertEqual(s.medium, 0)
        self.assertEqual(s.low, 2)
        self.assertEqual(s.resolved, 1)
        self.assertEqual(s.ignored, 1)
        self.assertEqual(s.auto_fixed, 1)
        self.assertEqual(s.open_total, 3)
        self.assertEqual(s.total, 5)


class TestDetectionAlgorithms(unittest.TestCase):
    def test_detect_expired_claims(self):
        principles = [
            {
                "id": 1,
                "type": "claim",
                "doc_path": "roadmap.md",
                "doc_title": "Roadmap",
                "content": "Our release deadline was 2025-01-01 for MVP launch.",
            },
            {
                "id": 2,
                "type": "claim",
                "doc_path": "history/archive.md",
                "doc_title": "Old Archive",
                "content": "The deadline was 2025-01-01.",
            },
            {
                "id": 3,
                "type": "claim",
                "doc_path": "notes.md",
                "doc_title": "Notes",
                "content": "Generated at 2024-01-01 for reporting.",
            },
        ]
        issues = _detect_expired_claims(principles, today=date(2026, 9, 1))
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].id.startswith("C-"), True)
        self.assertEqual(issues[0].type, "expired_claim")
        self.assertEqual(issues[0].severity, "high")
        self.assertIn("expired ~", issues[0].description)

    def test_detect_duplicate_principles(self):
        principles = [
            {
                "id": 10,
                "type": "principle",
                "doc_path": "Alpha.md",
                "content": "Every module must maintain a strict single-responsibility boundary without leaking state.",
                "confidence": 0.9,
            },
            {
                "id": 11,
                "type": "principle",
                "doc_path": "Beta.md",
                "content": "Every module must maintain a strict single-responsibility boundary without leaking state.",
                "confidence": 0.85,
            },
        ]
        issues = _detect_duplicate_principles(principles)
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].type, "duplicate_principle")
        self.assertEqual(issues[0].subtype, "exact")

    def test_detect_inconsistent_terms(self):
        principles = [
            {"id": 20, "type": "principle", "doc_path": "A.md", "content": "The GraphQL endpoint is fast."},
            {"id": 21, "type": "principle", "doc_path": "B.md", "content": "Use graphql for data fetching."},
            {"id": 22, "type": "principle", "doc_path": "C.md", "content": "GraphQL queries must be verified."},
        ]
        issues = _detect_inconsistent_terms(principles)
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].type, "inconsistent_term")
        self.assertEqual(issues[0].term, "graphql")
        self.assertEqual(set(issues[0].variants), {"GraphQL", "graphql"})

    def test_repair_broken_links(self):
        text = "Check [[MissingLink]] and [[target_doc]] along with [[BROKEN_CASE]]."
        all_stems = {"target_doc", "broken_case"}
        dead_titles = {"MissingLink", "BROKEN_CASE"}
        repaired = _repair_broken_links(text, dead_titles, all_stems)
        self.assertNotIn("[[MissingLink]]", repaired)
        self.assertIn("[[target_doc]]", repaired)
        self.assertIn("[[broken_case]]", repaired)


class TestEndToEndLintPipeline(unittest.TestCase):
    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.vault_path = Path(self.temp_dir.name).resolve()
        (self.vault_path / ".understory").mkdir(parents=True, exist_ok=True)

        # Create note A and note B
        (self.vault_path / "NoteA.md").write_text("# Note A\nLinks to [[NoteB]] and [[DeadTarget]].\n", encoding="utf-8")
        (self.vault_path / "NoteB.md").write_text("# Note B\nLinks to [[NoteA]].\n", encoding="utf-8")

        # Init principles db with a dummy principle
        db_path = self.vault_path / ".understory" / "principles.sqlite"
        conn = sqlite3.connect(str(db_path))
        conn.execute(
            "CREATE TABLE principles (id INTEGER PRIMARY KEY, doc_path TEXT, doc_title TEXT, "
            "type TEXT, content TEXT, confidence REAL, scope TEXT, updated_at TEXT, deleted_at TEXT)"
        )
        conn.execute(
            "INSERT INTO principles VALUES (1, 'NoteA.md', 'Note A', 'claim', "
            "'Launch deadline was 2024-01-01 for first release.', 0.9, 'local', '2024-01-01T00:00:00', NULL)"
        )
        conn.commit()
        conn.close()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_lint_vault_execution_and_dashboard_generation(self):
        # First scan: detection without auto-fix
        report = lint_vault(self.vault_path, auto_fix=False)
        self.assertIsInstance(report, LintReport)
        self.assertEqual(report.status, "ok")
        self.assertEqual(report.total_docs_scanned, 2)
        self.assertEqual(report.total_principles_scanned, 1)

        conflicts_json = self.vault_path / ".understory" / "conflicts.json"
        self.assertTrue(conflicts_json.exists())
        conflicts_data = json.loads(conflicts_json.read_text(encoding="utf-8"))
        self.assertIn("summary", conflicts_data)
        self.assertIn("issues", conflicts_data)

        # Dashboard markdown exists
        board_md = self.vault_path / ".understory" / "conflicts.md"
        self.assertTrue(board_md.exists())
        board_content = board_md.read_text(encoding="utf-8")
        self.assertIn("# Understory Conflict Dashboard", board_content)

        # Dead link issue should be detected
        dead_issues = [i for i in report.issues if i.type == "dead_link"]
        self.assertEqual(len(dead_issues), 1)
        self.assertEqual(dead_issues[0].auto_fixed, False)

        # Second scan: with auto-fix
        fix_report = lint_vault(self.vault_path, auto_fix=True)
        self.assertGreaterEqual(fix_report.summary.auto_fixed, 1)
        note_a_text = (self.vault_path / "NoteA.md").read_text(encoding="utf-8")
        self.assertNotIn("[[DeadTarget]]", note_a_text)

    def test_cli_lint_subcommand(self):
        cli = str(SCRIPTS_DIR / "vault_cli.py")
        cmd = [sys.executable, cli, "lint", "--vault", str(self.vault_path), "--json"]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data.get("status"), "ok")
        self.assertIn("summary", data)
        self.assertIn("open_total", data["summary"])
        self.assertIn("issues", data)
        self.assertIn("duration_ms", data)

    def test_attachment_links_preserved_and_not_deleted(self):
        # Create an attachment file (e.g. PDF and PNG)
        res_dir = self.vault_path / "Resources"
        res_dir.mkdir(parents=True, exist_ok=True)
        pdf_file = res_dir / "lecture_slides.pdf"
        pdf_file.write_bytes(b"%PDF-1.4 dummy content")
        png_file = res_dir / "diagram.png"
        png_file.write_bytes(b"\x89PNG dummy content")

        # Create note linking to both attachments and a dead markdown note
        note_c = self.vault_path / "NoteC.md"
        note_c.write_text(
            "# Note C\n\n"
            "See [[lecture_slides.pdf]] and [[Resources/diagram.png]] for details.\n"
            "Also see [[NonExistentNote]].\n",
            encoding="utf-8",
        )

        report = lint_vault(self.vault_path, auto_fix=False)
        dead_issues = [i for i in report.issues if i.type == "dead_link" and i.status == "open"]
        # Only NonExistentNote and DeadTarget (from NoteA) should be dead, NOT lecture_slides.pdf or diagram.png
        dead_links = [i.link_text for i in dead_issues]
        self.assertIn("[[NonExistentNote]]", dead_links)
        self.assertNotIn("[[lecture_slides.pdf]]", dead_links)
        self.assertNotIn("[[diagram.png]]", dead_links)

        # Run with auto_fix=True
        lint_vault(self.vault_path, auto_fix=True)
        updated_text = note_c.read_text(encoding="utf-8")
        self.assertIn("[[lecture_slides.pdf]]", updated_text)
        self.assertIn("[[Resources/diagram.png]]", updated_text)
        self.assertNotIn("[[NonExistentNote]]", updated_text)


if __name__ == "__main__":
    unittest.main()
