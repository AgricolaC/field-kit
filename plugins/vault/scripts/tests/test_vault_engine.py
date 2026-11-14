#!/usr/bin/env python3
"""
test_vault_engine.py —— Integration tests for unified Vault Engine and CLI.
Verifies co-located vector + link topology storage, graph analysis, and offline linting.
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

from semantic_engine import SemanticEngine, extract_wikilinks
from graph_analyzer import analyze
from lint import lint_vault


class TestVaultEngine(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.vault_path = Path(self.test_dir) / "TestVault"
        self.vault_path.mkdir(parents=True)
        (self.vault_path / ".obsidian").mkdir()

        # Create sample notes with explicit wikilinks and semantic relationships
        note_a = self.vault_path / "NoteA.md"
        note_a.write_text(
            "# Machine Learning Basics\n\n"
            "Supervised learning algorithms optimize an empirical loss function.\n"
            "See also [[NoteB]] and [[NoteC#Algorithms|Advanced Note]].\n",
            encoding="utf-8"
        )

        note_b = self.vault_path / "NoteB.md"
        note_b.write_text(
            "# Optimization Dynamics\n\n"
            "Gradient descent and stochastic momentum paths traverse loss landscapes.\n"
            "References [[NoteA]] for core foundations and [[MissingNote]] for dead link test.\n",
            encoding="utf-8"
        )

        note_c = self.vault_path / "NoteC.md"
        note_c.write_text(
            "# Convex Optimization\n\n"
            "Convex loss landscapes guarantee that local minima are global minima.\n"
            "Connects to [[NoteB]].\n",
            encoding="utf-8"
        )

        # Standalone isolated note for orphan testing
        note_orphan = self.vault_path / "OrphanNote.md"
        note_orphan.write_text(
            "# Unconnected Thought\n\n"
            "This note has no outgoing links and no incoming links from any other note.\n",
            encoding="utf-8"
        )

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_wikilink_extraction(self):
        content = "Link to [[Alpha]], aliased [[Beta|Display]], anchor [[Gamma#Section]], and [[Delta#Sec|Label]]."
        links = extract_wikilinks(content, "test.md")
        stems = [l.target_stem for l in links]
        self.assertEqual(stems, ["Alpha", "Beta", "Gamma", "Delta"])

    def test_indexing_creates_chunks_and_links(self):
        db_path = self.vault_path / ".understory" / "vectors.sqlite"
        engine = SemanticEngine(db_path=str(db_path))
        summary = engine.index_vault(vault_root=str(self.vault_path), incremental=False)

        self.assertEqual(summary["indexed_files"], 4)
        self.assertGreater(summary["total_chunks"], 0)
        self.assertGreater(summary["total_links"], 0)

        # Inspect SQLite tables directly
        conn = sqlite3.connect(str(db_path))
        chunks_count = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        links_count = conn.execute("SELECT COUNT(*) FROM note_links").fetchone()[0]
        links_data = conn.execute("SELECT source_path, target_stem FROM note_links ORDER BY source_path, target_stem").fetchall()
        conn.close()

        self.assertEqual(chunks_count, summary["total_chunks"])
        self.assertEqual(links_count, summary["total_links"])

        # Check that NoteA links to NoteB and NoteC
        note_a_links = [target for src, target in links_data if "NoteA.md" in src]
        self.assertIn("NoteB", note_a_links)
        self.assertIn("NoteC", note_a_links)

    def test_topology_retrieval(self):
        db_path = self.vault_path / ".understory" / "vectors.sqlite"
        engine = SemanticEngine(db_path=str(db_path))
        engine.index_vault(vault_root=str(self.vault_path))

        topo = engine.topology()
        self.assertEqual(len(topo.nodes), 4)
        self.assertGreater(len(topo.links), 0)
        self.assertEqual(len(topo.centroids), 4)
        self.assertEqual(len(topo.emb_map), 4)
        self.assertEqual(topo.missing, ())

    def test_topology_reports_stale_schema(self):
        """A store written before note_links existed is reported, not read as empty."""
        import sqlite3
        db_path = self.vault_path / ".understory" / "vectors.sqlite"
        engine = SemanticEngine(db_path=str(db_path))
        engine.index_vault(vault_root=str(self.vault_path))

        with sqlite3.connect(str(db_path)) as conn:
            conn.execute("DROP TABLE note_links")

        stale = SemanticEngine.open_existing(str(db_path))
        topo = stale.topology()
        self.assertIn("note_links", topo.missing)
        self.assertEqual(topo.links, [])
        self.assertEqual(len(topo.emb_map), 4)

    def test_uninitialised_principles_store_yields_no_supersede_edges(self):
        """An empty principles.sqlite means no principles yet, not a broken analysis."""
        import sqlite3
        from graph_analyzer import extract_supersede_edges

        empty = self.vault_path / ".understory" / "principles.sqlite"
        empty.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(empty))
        try:
            self.assertEqual(extract_supersede_edges(conn), [])
        finally:
            conn.close()

    def test_graph_analysis_completes_without_a_principles_store(self):
        db_path = self.vault_path / ".understory" / "vectors.sqlite"
        engine = SemanticEngine(db_path=str(db_path))
        engine.index_vault(vault_root=str(self.vault_path))
        (self.vault_path / ".understory" / "principles.sqlite").touch()

        res = analyze(self.vault_path)
        self.assertEqual(res["status"], "ok")
        self.assertTrue((self.vault_path / ".understory" / "edge_stats.json").exists())

    def test_open_existing_does_not_create_a_store(self):
        self.assertIsNone(
            SemanticEngine.open_existing(str(self.vault_path / ".understory" / "absent.sqlite")))

    def test_graph_analyzer_offline_execution(self):
        db_path = self.vault_path / ".understory" / "vectors.sqlite"
        engine = SemanticEngine(db_path=str(db_path))
        engine.index_vault(vault_root=str(self.vault_path))

        res = analyze(self.vault_path)
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["communities"], 1)
        self.assertTrue((self.vault_path / ".understory" / "community_clusters.json").exists())
        self.assertTrue((self.vault_path / ".understory" / "god_nodes.json").exists())

    def test_lint_offline_and_fix_dead_links(self):
        db_path = self.vault_path / ".understory" / "vectors.sqlite"
        engine = SemanticEngine(db_path=str(db_path))
        engine.index_vault(vault_root=str(self.vault_path))

        # Initial lint: should detect MissingNote dead link
        report = lint_vault(self.vault_path, auto_fix=False)
        self.assertEqual(report["status"], "ok")
        # Lint is offline by construction: it reports no model-dependent state.
        self.assertNotIn("llm_available", report)

        conflicts_file = self.vault_path / ".understory" / "conflicts.json"
        self.assertTrue(conflicts_file.exists())
        conflicts = json.loads(conflicts_file.read_text(encoding="utf-8"))
        dead_link_issues = [i for i in conflicts["issues"] if i["type"] == "dead_link"]
        self.assertGreaterEqual(len(dead_link_issues), 1)

        # Fix dead links
        fix_report = lint_vault(self.vault_path, auto_fix=True)
        self.assertEqual(fix_report["status"], "ok")
        note_b_content = (self.vault_path / "NoteB.md").read_text(encoding="utf-8")
        self.assertNotIn("[[MissingNote]]", note_b_content)

    def test_cli_subcommands(self):
        cli = str(SCRIPTS_DIR / "vault_cli.py")

        # 1. Index via CLI with --json
        cmd = [sys.executable, cli, "index", "--vault", str(self.vault_path), "--json"]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertIn("indexed_files", data)
        self.assertIn("total_links", data)

        # 2. Graph via CLI with --json
        cmd = [sys.executable, cli, "graph", "--vault", str(self.vault_path), "--json"]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data.get("status"), "ok")

        # 3. Lint via CLI with --json
        cmd = [sys.executable, cli, "lint", "--vault", str(self.vault_path), "--json"]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data.get("status"), "ok")


if __name__ == "__main__":
    unittest.main()
