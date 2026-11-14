#!/usr/bin/env python3
import os
import sys
import tempfile
import unittest
from pathlib import Path

# Add scripts directory to path
SCRIPTS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS_DIR))

from note_adapter import VaultNote, ProvenanceMetadata
from provenance import ProvenanceManager


class TestProvenanceDirect(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.dir_path = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_attach_and_read_provenance_via_vault_note(self):
        file_path = self.dir_path / "test_note.md"
        file_path.write_text("# Test Note\n\nSome body text here.\n", encoding="utf-8")

        meta = ProvenanceMetadata(
            agent_harness="agy",
            session_id="06afa2dc-63aa-49cd-ba6c-2781dbe300f6",
            created_at="2026-08-23T05:20:00+02:00",
            session_note="[[2026-08-23_Test_Session]]",
            prompt_summary="Ingest DSML exam analysis",
        )

        note = VaultNote.load(file_path)
        success = note.attach_provenance(meta, auto_index=False)
        self.assertTrue(success)

        read_note = VaultNote.load(file_path)
        read_meta = read_note.provenance
        self.assertIsNotNone(read_meta)
        self.assertEqual(read_meta.agent_harness, "agy")
        self.assertEqual(read_meta.session_id, "06afa2dc-63aa-49cd-ba6c-2781dbe300f6")
        self.assertEqual(read_meta.session_note, "[[2026-08-23_Test_Session]]")
        self.assertEqual(read_meta.prompt_summary, "Ingest DSML exam analysis")

    def test_attach_preserves_existing_frontmatter(self):
        file_path = self.dir_path / "existing_note.md"
        content = """---
type: literature
tags:
  - machine-learning
status: unread
---

# Existing Title
Body content.
"""
        file_path.write_text(content, encoding="utf-8")

        meta = ProvenanceMetadata(
            agent_harness="claude-code",
            session_id="session-xyz-123",
            created_at="2026-08-23T05:25:00+02:00",
            session_note="[[2026-08-23_Claude_Ingest]]",
            prompt_summary="Update literature references",
        )

        note = VaultNote.load(file_path)
        success = note.attach_provenance(meta, auto_index=False)
        self.assertTrue(success)

        updated_text = file_path.read_text(encoding="utf-8")
        self.assertIn("type: literature", updated_text)
        self.assertIn("machine-learning", updated_text)
        self.assertIn("status: unread", updated_text)
        self.assertIn("claude-code", updated_text)
        self.assertIn("session-xyz-123", updated_text)

        read_note = VaultNote.load(file_path)
        self.assertEqual(read_note.get_property("type"), "literature")
        self.assertEqual(read_note.get_property("status"), "unread")
        read_meta = read_note.provenance
        self.assertIsNotNone(read_meta)
        self.assertEqual(read_meta.agent_harness, "claude-code")
        self.assertEqual(read_meta.session_id, "session-xyz-123")

    def test_attach_with_leading_whitespace(self):
        file_path = self.dir_path / "whitespace_note.md"
        content = """  \n\n---
title: Note With Leading Whitespace
tags: [test]
---

# Heading
Some content here.
"""
        file_path.write_text(content, encoding="utf-8")

        meta = ProvenanceMetadata(
            agent_harness="codex",
            session_id="codex-sess-999",
            created_at="2026-08-23T05:30:00+02:00",
            session_note="[[2026-08-23_Codex_Run]]",
            prompt_summary="Refactor parser",
        )

        note = VaultNote.load(file_path)
        success = note.attach_provenance(meta, auto_index=False)
        self.assertTrue(success)

        raw = file_path.read_text(encoding="utf-8")
        self.assertEqual(raw.count("---"), 2)

        read_note = VaultNote.load(file_path)
        read_meta = read_note.provenance
        self.assertIsNotNone(read_meta)
        self.assertEqual(read_meta.agent_harness, "codex")
        self.assertEqual(read_meta.session_id, "codex-sess-999")

    def test_special_chars_and_multiline_summary(self):
        file_path = self.dir_path / "multiline_note.md"
        file_path.write_text("# Note\nBody\n", encoding="utf-8")

        summary = 'Fix issue: "Unterminated string" in sql query\nDetails: nested colons: [[Link]]'
        meta = ProvenanceMetadata(
            agent_harness="grok",
            session_id="grok-session-777",
            created_at="2026-08-23T05:35:00+02:00",
            session_note="[[2026-08-23_Grok_Fix]]",
            prompt_summary=summary,
        )

        note = VaultNote.load(file_path)
        success = note.attach_provenance(meta, auto_index=False)
        self.assertTrue(success)

        read_note = VaultNote.load(file_path)
        read_meta = read_note.provenance
        self.assertIsNotNone(read_meta)
        self.assertEqual(read_meta.prompt_summary, summary)

    def test_deprecated_provenance_manager_shim(self):
        file_path = self.dir_path / "shim_note.md"
        file_path.write_text("# Shim Note\nBody content\n", encoding="utf-8")

        meta = ProvenanceMetadata(
            agent_harness="agy",
            session_id="shim-session-001",
            created_at="2026-08-23T06:00:00+02:00",
            session_note="[[ShimSession]]",
            prompt_summary="Testing compatibility shim",
        )

        success = ProvenanceManager.attach_provenance(str(file_path), meta)
        self.assertTrue(success)

        read_meta = ProvenanceManager.read_provenance(str(file_path))
        self.assertIsNotNone(read_meta)
        self.assertEqual(read_meta.agent_harness, "agy")
        self.assertEqual(read_meta.session_id, "shim-session-001")


if __name__ == "__main__":
    unittest.main()

