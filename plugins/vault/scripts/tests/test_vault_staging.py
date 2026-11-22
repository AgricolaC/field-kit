#!/usr/bin/env python3
"""test_vault_staging.py —— Integration tests for unified Obsidian staging seam."""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
ROOT = SCRIPTS_DIR.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from note_adapter import VaultNote
from provenance import ProvenanceMetadata
from semantic_engine import SemanticEngine
from vault_staging import (
    StagedVaultNote,
    is_supported_ingest_file,
    stage_note_in_vault,
)


class TestVaultStaging(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.vault_path = Path(self.test_dir) / "TestVault"
        self.vault_path.mkdir(parents=True)
        (self.vault_path / ".obsidian").mkdir()
        (self.vault_path / ".understory").mkdir()

        # Initialize vectors.sqlite in the vault
        db_path = self.vault_path / ".understory" / "vectors.sqlite"
        self.engine = SemanticEngine(db_path=str(db_path))

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_stage_text_note_and_index(self):
        txt_file = Path(self.test_dir) / "quantum_mechanics.md"
        txt_file.write_text(
            "# Wave Mechanics\n\nSchrodinger equation governs unitary time evolution of states.\n",
            encoding="utf-8",
        )

        prov = ProvenanceMetadata(
            agent_harness="agy",
            session_id="sess-staging-42",
            created_at="2026-09-14T10:00:00Z",
            prompt_summary="Ingest physics notes",
        )

        staged = stage_note_in_vault(
            source_path=txt_file,
            vault_root=self.vault_path,
            provenance=prov,
            auto_index=True,
        )

        expected_staged = (self.vault_path / "00_Inbox" / "staging" / "quantum_mechanics.staged.md").resolve()
        self.assertEqual(staged.target_path, expected_staged)
        self.assertTrue(expected_staged.exists())
        self.assertEqual(staged.source_file, "[[quantum_mechanics.md]]")
        self.assertEqual(staged.source_type, "text")
        self.assertTrue(staged.indexed)

        # Verify note properties
        note = VaultNote.load(expected_staged)
        self.assertEqual(note.get_property("status"), "staged")
        self.assertEqual(note.get_property("type"), "staged-ingest")
        self.assertEqual(note.get_property("source-file"), "[[quantum_mechanics.md]]")
        self.assertIsNotNone(note.provenance)
        self.assertEqual(note.provenance.session_id, "sess-staging-42")

        # Verify vector index in vectors.sqlite
        db_path = self.vault_path / ".understory" / "vectors.sqlite"
        conn = sqlite3.connect(str(db_path))
        chunks = conn.execute(
            "SELECT COUNT(*) FROM chunks WHERE doc_path LIKE '%quantum_mechanics.staged.md%'"
        ).fetchone()[0]
        conn.close()
        self.assertGreater(chunks, 0)

    def test_stage_transcript_json(self):
        json_file = Path(self.test_dir) / "lecture.json"
        data = {
            "segments": [
                {"start": 0.0, "end": 15.0, "text": "Welcome to deep reinforcement learning."},
                {"start": 15.0, "end": 45.0, "text": "Today we derive the policy gradient theorem."},
            ]
        }
        json_file.write_text(json.dumps(data), encoding="utf-8")

        staged = stage_note_in_vault(
            source_path=json_file,
            vault_root=self.vault_path,
            auto_index=True,
        )

        self.assertEqual(staged.source_type, "transcript")
        content = staged.target_path.read_text(encoding="utf-8")
        self.assertIn("**[00:00]** Welcome to deep reinforcement learning.", content)
        self.assertIn("**[00:15]** Today we derive the policy gradient theorem.", content)

    def test_stage_transcript_vtt(self):
        vtt_file = Path(self.test_dir) / "subtitles.vtt"
        vtt_content = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:04.000\n"
            "Gradient descent iteratively updates parameters.\n\n"
            "00:00:04.000 --> 00:00:08.000\n"
            "Step size is modulated by learning rate.\n"
        )
        vtt_file.write_text(vtt_content, encoding="utf-8")

        staged = stage_note_in_vault(
            source_path=vtt_file,
            vault_root=self.vault_path,
            auto_index=True,
        )

        self.assertEqual(staged.source_type, "transcript")
        content = staged.target_path.read_text(encoding="utf-8")
        self.assertIn("Gradient descent iteratively updates parameters.", content)

    @patch("bin.lib.extract_media.rasterize_page")
    @patch("bin.lib.extract_media.extract_page_text")
    @patch("bin.lib.extract_media.get_pdf_metadata")
    def test_stage_pdf_dual_pass_mock(self, mock_meta, mock_text, mock_raster):
        mock_meta.return_value = {"Pages": "2"}
        mock_text.side_effect = [
            ("Digital text content for the first page with sufficient length " * 5, 300),
            ("Short caption diagram", 21),
        ]

        def fake_raster(pdf_path, page_num, output_dir, stem, dpi=200):
            output_dir.mkdir(parents=True, exist_ok=True)
            img = output_dir / f"{stem}_page_{page_num}.png"
            img.write_text("dummy-png-data", encoding="utf-8")
            return img

        mock_raster.side_effect = fake_raster

        pdf_file = Path(self.test_dir) / "technical_paper.pdf"
        pdf_file.write_text("%PDF-1.4 dummy", encoding="utf-8")

        staged = stage_note_in_vault(
            source_path=pdf_file,
            vault_root=self.vault_path,
            char_threshold=200,
            auto_index=True,
        )

        self.assertEqual(staged.source_type, "pdf")
        self.assertEqual(staged.metadata["total-pages"], 2)
        self.assertEqual(staged.metadata["digital-pages"], 1)
        self.assertEqual(staged.metadata["scanned-pages"], 1)
        self.assertEqual(len(staged.attachments), 1)

        att_path = self.vault_path / "00_Inbox" / "staging" / "attachments" / staged.attachments[0]
        self.assertTrue(att_path.exists())

        content = staged.target_path.read_text(encoding="utf-8")
        self.assertIn("## 📑 Page 1 [Digital — 300 chars]", content)
        self.assertIn("## 🖼️ Page 2 [Scanned / Visual — 21 chars]", content)
        self.assertIn(f"![[ {staged.attachments[0]} ]]", content)

    def test_is_supported_ingest_file(self):
        f1 = Path(self.test_dir) / "doc.pdf"
        f1.touch()
        self.assertTrue(is_supported_ingest_file(f1))

        f2 = Path(self.test_dir) / "doc.txt"
        f2.touch()
        self.assertTrue(is_supported_ingest_file(f2))

        f3 = Path(self.test_dir) / "unsupported.bin"
        f3.touch()
        self.assertFalse(is_supported_ingest_file(f3))

    def test_cli_ingest_and_search(self):
        cli = str(SCRIPTS_DIR / "vault_cli.py")
        raw_doc = Path(self.test_dir) / "information_theory.txt"
        raw_doc.write_text(
            "# Shannon Entropy\n\nEntropy quantifies expected information content of distributions.\n",
            encoding="utf-8",
        )

        # CLI ingest single text file
        cmd = [
            sys.executable,
            cli,
            "ingest",
            str(raw_doc),
            "--vault",
            str(self.vault_path),
            "--agent",
            "claude-code",
            "--session",
            "sess-info-99",
            "--json",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["total_files"], 1)
        res = data["results"][0]
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["type"], "text")
        self.assertTrue(Path(res["staged_note"]).exists())

        # Verify search retrieves newly staged note immediately
        cmd_search = [
            sys.executable,
            cli,
            "search",
            "expected information content",
            "--vault",
            str(self.vault_path),
            "--json",
        ]
        proc_search = subprocess.run(cmd_search, capture_output=True, text=True)
        self.assertEqual(proc_search.returncode, 0, proc_search.stderr)
        search_data = json.loads(proc_search.stdout)
        self.assertGreater(len(search_data["hits"]), 0)
        self.assertIn("information_theory.staged.md", search_data["hits"][0]["doc_path"])

    def test_stage_note_deduplicates_unchanged_source_unless_forced(self):
        txt_file = Path(self.test_dir) / "dedup_source.md"
        txt_file.write_text("# Dedup Title\n\nStable content.\n", encoding="utf-8")

        first = stage_note_in_vault(source_path=txt_file, vault_root=self.vault_path, auto_index=True)
        self.assertFalse(first.metadata.get("deduplicated", False))
        self.assertIn("source-sha256", first.metadata)

        with patch("vault_staging.extract_media") as mock_extract:
            second = stage_note_in_vault(source_path=txt_file, vault_root=self.vault_path, auto_index=True)
            mock_extract.assert_not_called()
        self.assertTrue(second.metadata.get("deduplicated", False))

        # Force re-extraction bypasses dedup
        third = stage_note_in_vault(source_path=txt_file, vault_root=self.vault_path, auto_index=True, force=True)
        self.assertFalse(third.metadata.get("deduplicated", False))

    def test_cli_ingest_exposes_mode_and_force_flags(self):
        from vault_cli import build_parser
        args = build_parser().parse_args(["ingest", "/tmp/paper.pdf", "--mode", "technical", "--force"])
        self.assertEqual(args.mode, "technical")
        self.assertTrue(args.force)


if __name__ == "__main__":
    unittest.main()
