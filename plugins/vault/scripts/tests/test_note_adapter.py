#!/usr/bin/env python3
"""
test_note_adapter.py —— Integration tests for VaultNote deep document adapter and CLI commands.
"""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS_DIR))

from note_adapter import (
    VaultNote,
    ProvenanceMetadata,
    NoteLink,
    extract_wikilinks,
    WIKILINK_RE,
    normalize_stem,
    singularize_token,
    fuzzy_match_stem,
)
from semantic_engine import SemanticEngine
from graph_analyzer import _resolve_wikilink


class TestStemNormalization(unittest.TestCase):
    def test_singularize_token(self):
        self.assertEqual(singularize_token("transformers"), "transformer")
        self.assertEqual(singularize_token("networks"), "network")
        self.assertEqual(singularize_token("categories"), "category")
        self.assertEqual(singularize_token("matrices"), "matrix")
        self.assertEqual(singularize_token("hypotheses"), "hypothesis")
        self.assertEqual(singularize_token("classes"), "class")
        self.assertEqual(singularize_token("losses"), "loss")
        self.assertEqual(singularize_token("status"), "status")
        self.assertEqual(singularize_token("corpus"), "corpus")
        self.assertEqual(singularize_token("process"), "process")
        self.assertEqual(singularize_token("alias"), "alias")
        self.assertEqual(singularize_token("bayes"), "bayes")
        self.assertEqual(singularize_token("yes"), "yes")
        self.assertEqual(singularize_token("eyes"), "eye")
        self.assertEqual(singularize_token("transformer"), "transformer")

    def test_normalize_stem(self):
        self.assertEqual(normalize_stem("Neural Networks"), "neural network")
        self.assertEqual(normalize_stem("transformers"), "transformer")
        self.assertEqual(normalize_stem("Attention-Mechanisms"), "attention mechanism")
        # NFKC diacritics / unicode normalization
        self.assertEqual(normalize_stem("Ｔｒａｎｓｆｏｒｍｅｒｓ"), "transformer")
        self.assertEqual(normalize_stem("Naïve_Bayes"), "naïve bayes")
        # Punctuation stripping around tokens
        self.assertEqual(normalize_stem("Transformers (Models)"), "transformer model")
        self.assertEqual(normalize_stem("[Attention] {Mechanisms}!"), "attention mechanism")

    def test_fuzzy_match_stem(self):
        candidates = ["Neural Network", "Transformer Model", "Graph Analysis"]
        self.assertEqual(fuzzy_match_stem("Neural Networks", candidates), "Neural Network")
        self.assertEqual(fuzzy_match_stem("transformer models", candidates), "Transformer Model")
        self.assertEqual(fuzzy_match_stem("graph-analysis", candidates), "Graph Analysis")
        self.assertIsNone(fuzzy_match_stem("Nonexistent Note", candidates))
        # Supports general Iterable (set, generator)
        candidate_set = {"Neural Network", "Transformer Model"}
        self.assertEqual(fuzzy_match_stem("Neural Networks", candidate_set), "Neural Network")
        self.assertEqual(fuzzy_match_stem("transformer models", (c for c in candidates)), "Transformer Model")

    def test_graph_analyzer_resolve_wikilink_plural_fallback(self):
        with tempfile.TemporaryDirectory() as td:
            vp = Path(td)
            (vp / "Transformer.md").write_text("# Transformer\n", encoding="utf-8")
            (vp / "Deep Learning").mkdir()
            (vp / "Deep Learning" / "Neural Network.md").write_text("# Neural Network\n", encoding="utf-8")

            # Exact match
            self.assertEqual(_resolve_wikilink(vp, "Transformer"), "Transformer.md")
            # Plural fallback
            self.assertEqual(_resolve_wikilink(vp, "Transformers"), "Transformer.md")
            self.assertEqual(_resolve_wikilink(vp, "Neural Networks"), "Deep Learning/Neural Network.md")
            # Unknown returns None
            self.assertIsNone(_resolve_wikilink(vp, "Unknown Note"))



class TestNoteAdapter(unittest.TestCase):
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

    def test_create_and_load_note(self):
        note_file = self.vault_path / "LinearAlgebra.md"
        prov = ProvenanceMetadata(
            agent_harness="agy",
            session_id="sess-12345678",
            created_at="2026-09-03T12:00:00Z",
            session_note="[[SessionLog]]",
            prompt_summary="Derive singular value decomposition"
        )

        note = VaultNote.create(
            file_path=note_file,
            body="# SVD\n\nSingular Value Decomposition decomposes matrices into orthogonal bases.\nSee [[MatrixFactorization]].\n",
            title="Singular Value Decomposition",
            tags=["math", "linear-algebra"],
            aliases=["SVD", "PCA-Foundation"],
            metadata={"status": "evergreen"},
            provenance=prov,
            auto_index=True,
            vault_root=self.vault_path
        )

        self.assertTrue(note_file.exists())
        self.assertEqual(note.get_property("title"), "Singular Value Decomposition")
        self.assertEqual(note.get_property("tags"), ["math", "linear-algebra"])
        self.assertEqual(note.get_property("status"), "evergreen")
        self.assertIsNotNone(note.provenance)
        self.assertEqual(note.provenance.agent_harness, "agy")

        # Verify load parses correctly
        loaded = VaultNote.load(note_file)
        self.assertEqual(loaded.get_property("title"), "Singular Value Decomposition")
        self.assertEqual(loaded.get_property("tags"), ["math", "linear-algebra"])
        self.assertEqual(loaded.provenance.session_id, "sess-12345678")
        self.assertIn("Singular Value Decomposition decomposes", loaded.body)

        # Verify auto-indexing populated vectors.sqlite
        db_path = self.vault_path / ".understory" / "vectors.sqlite"
        conn = sqlite3.connect(str(db_path))
        chunks = conn.execute("SELECT COUNT(*) FROM chunks WHERE doc_path LIKE '%LinearAlgebra.md%'").fetchone()[0]
        links = conn.execute("SELECT target_stem FROM note_links WHERE source_path LIKE '%LinearAlgebra.md%'").fetchall()
        conn.close()

        self.assertGreater(chunks, 0)
        self.assertEqual(sorted([l[0] for l in links]), ["MatrixFactorization", "SessionLog"])


    def test_link_validation(self):
        # Create a real target note
        target_note = self.vault_path / "ExistingNote.md"
        VaultNote.create(target_note, body="Real content.", title="Existing Note", auto_index=False)

        source_note = self.vault_path / "SourceNote.md"
        note = VaultNote.create(
            source_note,
            body="Link to [[ExistingNote]] and link to [[GhostNote]].",
            auto_index=False
        )

        broken = note.validate_links(vault_root=self.vault_path)
        self.assertEqual(broken, ["GhostNote"])

    def test_set_property_and_save(self):
        note_file = self.vault_path / "Concept.md"
        note = VaultNote.create(note_file, body="Body content.", tags=["draft"], auto_index=True, vault_root=self.vault_path)

        note.set_property("status", "reviewed")
        note.set_property("score", 95)
        note.save(auto_index=True, vault_root=self.vault_path)

        loaded = VaultNote.load(note_file)
        self.assertEqual(loaded.get_property("status"), "reviewed")
        self.assertEqual(loaded.get_property("score"), 95)

    def test_attach_provenance_native(self):
        note_file = self.vault_path / "AttachTest.md"
        note = VaultNote.create(
            note_file,
            body="Content before provenance.",
            title="Attach Test Note",
            tags=["provenance-test"],
            auto_index=False
        )

        meta = ProvenanceMetadata(
            agent_harness="claude-code",
            session_id="session-attach-123",
            created_at="2026-09-15T07:00:00Z",
            session_note="[[AttachSession]]",
            prompt_summary="Direct attach test"
        )

        ok = note.attach_provenance(meta, auto_index=True, vault_root=self.vault_path)
        self.assertTrue(ok)
        self.assertIsNotNone(note.provenance)
        self.assertEqual(note.provenance.agent_harness, "claude-code")
        self.assertEqual(note.provenance.session_id, "session-attach-123")

        # Reload from disk and verify persistence
        loaded = VaultNote.load(note_file)
        self.assertEqual(loaded.get_property("title"), "Attach Test Note")
        self.assertEqual(loaded.get_property("tags"), ["provenance-test"])
        self.assertIsNotNone(loaded.provenance)
        self.assertEqual(loaded.provenance.agent_harness, "claude-code")
        self.assertEqual(loaded.provenance.session_id, "session-attach-123")
        self.assertEqual(loaded.provenance.session_note, "[[AttachSession]]")
        self.assertEqual(loaded.provenance.prompt_summary, "Direct attach test")

        # Verify auto-index updated vectors.sqlite with session_note link
        db_path = self.vault_path / ".understory" / "vectors.sqlite"
        conn = sqlite3.connect(str(db_path))
        links = conn.execute("SELECT target_stem FROM note_links WHERE source_path LIKE '%AttachTest.md%'").fetchall()
        conn.close()
        self.assertIn("AttachSession", [l[0] for l in links])

    def test_cli_note_commands(self):
        cli = str(SCRIPTS_DIR / "vault_cli.py")
        note_p = self.vault_path / "TestCLI.md"

        # 1. note create
        cmd = [
            sys.executable, cli, "note", "create", str(note_p),
            "--title", "CLI Note Title",
            "--tags", "cli,automated",
            "--body", "Body of the note with [[TargetNote]].",
            "--agent", "claude-code",
            "--session", "sess-9999",
            "--vault", str(self.vault_path),
            "--json"
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["title"], "CLI Note Title")

        # 2. note read
        cmd = [sys.executable, cli, "note", "read", str(note_p), "--json"]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["frontmatter"]["title"], "CLI Note Title")
        self.assertEqual(data["provenance"]["agent_harness"], "claude-code")

        # 3. note set
        cmd = [
            sys.executable, cli, "note", "set", str(note_p),
            "--key", "review_state", "--val", "complete",
            "--vault", str(self.vault_path), "--json"
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["val"], "complete")

        # 4. note links
        cmd = [sys.executable, cli, "note", "links", str(note_p), "--vault", str(self.vault_path), "--json"]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["total_links"], 1)
        self.assertIn("TargetNote", data["broken_links"])

        # 5. legacy provenance subcommand
        prov_target = self.vault_path / "ProvLegacy.md"
        prov_target.write_text("# Legacy Note\n", encoding="utf-8")
        cmd = [
            sys.executable, cli, "provenance", str(prov_target),
            "--agent", "grok",
            "--session", "sess-legacy-777",
            "--summary", "Legacy compatibility test"
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Attached provenance to ProvLegacy.md", proc.stdout)

        loaded_legacy = VaultNote.load(prov_target)
        self.assertIsNotNone(loaded_legacy.provenance)
        self.assertEqual(loaded_legacy.provenance.agent_harness, "grok")


class TestWikilinkExtraction(unittest.TestCase):
    def test_extract_wikilinks_basic(self):
        links = extract_wikilinks("A simple link [[TargetNote]].", "note.md")
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0].source_path, "note.md")
        self.assertEqual(links[0].target_stem, "TargetNote")
        self.assertEqual(links[0].raw_link, "TargetNote")
        self.assertEqual(links[0].line_num, 1)

    def test_extract_wikilinks_pipe_alias(self):
        links = extract_wikilinks("Aliased [[TargetNote|Display Name]] link.", "note.md")
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0].target_stem, "TargetNote")
        self.assertEqual(links[0].raw_link, "TargetNote|Display Name")
        self.assertEqual(links[0].line_num, 1)

    def test_extract_wikilinks_heading_anchor(self):
        links = extract_wikilinks("Heading anchor [[TargetNote#Section Heading]] here.", "note.md")
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0].target_stem, "TargetNote")
        self.assertEqual(links[0].raw_link, "TargetNote#Section Heading")
        self.assertEqual(links[0].line_num, 1)

        # Heading anchor with pipe alias
        links_aliased = extract_wikilinks("[[TargetNote#Section Heading|Alias Text]]", "note.md")
        self.assertEqual(len(links_aliased), 1)
        self.assertEqual(links_aliased[0].target_stem, "TargetNote")
        self.assertEqual(links_aliased[0].raw_link, "TargetNote#Section Heading|Alias Text")

    def test_extract_wikilinks_block_ref(self):
        links = extract_wikilinks("Block reference [[TargetNote^block-id-123]].", "note.md")
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0].target_stem, "TargetNote")
        self.assertEqual(links[0].raw_link, "TargetNote^block-id-123")
        self.assertEqual(links[0].line_num, 1)

        # Block reference with pipe alias
        links_aliased = extract_wikilinks("[[TargetNote^block-id-123|Custom Block]]", "note.md")
        self.assertEqual(len(links_aliased), 1)
        self.assertEqual(links_aliased[0].target_stem, "TargetNote")
        self.assertEqual(links_aliased[0].raw_link, "TargetNote^block-id-123|Custom Block")

    def test_extract_wikilinks_multiple_per_line(self):
        content = "First [[Alpha]] and second [[Beta#Sec|B]] and third [[Gamma^blk]]."
        links = extract_wikilinks(content, "multi.md")
        self.assertEqual(len(links), 3)
        self.assertEqual([l.target_stem for l in links], ["Alpha", "Beta", "Gamma"])
        self.assertTrue(all(l.line_num == 1 for l in links))
        self.assertTrue(all(l.source_path == "multi.md" for l in links))

    def test_extract_wikilinks_multiline_line_numbers(self):
        content = "Line 1 with [[Link1]]\nLine 2 without\nLine 3 with [[Link2]] and [[Link3]]\n"
        links = extract_wikilinks(content, "doc.md")
        self.assertEqual(len(links), 3)
        self.assertEqual(links[0].target_stem, "Link1")
        self.assertEqual(links[0].line_num, 1)
        self.assertEqual(links[1].target_stem, "Link2")
        self.assertEqual(links[1].line_num, 3)
        self.assertEqual(links[2].target_stem, "Link3")
        self.assertEqual(links[2].line_num, 3)

    def test_wikilink_re_pattern(self):
        matches = list(WIKILINK_RE.finditer("Here is [[Match1]] and [[Match2|Alias]]"))
        self.assertEqual(len(matches), 2)
        self.assertEqual(matches[0].group(1), "Match1")
        self.assertEqual(matches[1].group(1), "Match2|Alias")

    def test_vault_note_extract_links(self):
        note = VaultNote(
            path="note.md",
            body="See [[RelatedNote#anchor|Alias]] and [[AnotherNote]]."
        )
        links = note.extract_links()
        self.assertEqual(len(links), 2)
        self.assertEqual(links[0].target_stem, "RelatedNote")
        self.assertEqual(links[0].raw_link, "RelatedNote#anchor|Alias")
        self.assertEqual(links[1].target_stem, "AnotherNote")

    def test_note_adapter_isolation_from_semantic_engine(self):
        """Verify note_adapter has no eager dependency on semantic_engine."""
        code = (
            "import sys; "
            "sys.path.insert(0, 'plugins/vault/scripts'); "
            "import note_adapter; "
            "assert 'semantic_engine' not in sys.modules, 'semantic_engine was eagerly imported!'; "
            "assert 'fastembed' not in sys.modules, 'fastembed was eagerly imported!'"
        )
        proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()
