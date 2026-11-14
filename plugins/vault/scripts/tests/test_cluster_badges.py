#!/usr/bin/env python3
"""
test_cluster_badges.py —— Tests for community cluster metadata in vault_cli.py search
per ADR-0024.
Verifies:
- _load_cluster_map parses .understory/community_clusters.json
- cmd_search attaches [Cluster: <name>] badge when cluster mapping exists
- cmd_search falls back cleanly to standard output when cluster file is missing
"""

import json
import os
import sys
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import MagicMock, patch

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import vault_cli


class TestClusterBadges(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.vault_path = Path(self.temp_dir.name)
        (self.vault_path / ".obsidian").mkdir(parents=True, exist_ok=True)
        (self.vault_path / ".understory").mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_load_cluster_map_missing_file_returns_empty(self):
        m = vault_cli._load_cluster_map(self.vault_path)
        self.assertEqual(m, {})

    def test_load_cluster_map_parses_communities(self):
        cluster_file = self.vault_path / ".understory" / "community_clusters.json"
        cluster_file.write_text(json.dumps({
            "status": "ok",
            "communities": [
                {
                    "id": 0,
                    "name": "Machine Learning",
                    "docs": [
                        "20_Concepts/Transformer Architecture.md",
                        "30_Academic Operations/PoliTO/Course.md"
                    ]
                },
                {
                    "id": 1,
                    "name": "Neuroscience",
                    "docs": [
                        "20_Concepts/Synaptic Plasticity.md"
                    ]
                }
            ]
        }), encoding="utf-8")

        m = vault_cli._load_cluster_map(self.vault_path)
        self.assertEqual(m.get("20_Concepts/Transformer Architecture.md"), "Machine Learning")
        self.assertEqual(m.get("Transformer Architecture"), "Machine Learning")
        self.assertEqual(m.get("Synaptic Plasticity"), "Neuroscience")
        self.assertIsNone(m.get("NonExistentNote"))

    def test_cmd_search_annotates_cluster_badge(self):
        # Create cluster file
        cluster_file = self.vault_path / ".understory" / "community_clusters.json"
        cluster_file.write_text(json.dumps({
            "status": "ok",
            "communities": [
                {
                    "id": 0,
                    "name": "Deep Learning",
                    "docs": ["20_Concepts/Backprop.md"]
                }
            ]
        }), encoding="utf-8")

        mock_hit1 = MagicMock()
        mock_hit1.doc_path = "20_Concepts/Backprop.md"
        mock_hit1.header_path = "Root"
        mock_hit1.score = 0.88
        mock_hit1.line_start = 1
        mock_hit1.excerpt = "Backpropagation computes gradients."

        mock_hit2 = MagicMock()
        mock_hit2.doc_path = "20_Concepts/Unclustered.md"
        mock_hit2.header_path = "Root"
        mock_hit2.score = 0.75
        mock_hit2.line_start = 1
        mock_hit2.excerpt = "Unclustered content."

        mock_store = MagicMock()
        mock_store.search.return_value = [mock_hit1, mock_hit2]

        args = Namespace(
            vault=str(self.vault_path),
            query="gradients",
            top_k=5,
            min_score=0.25,
            no_auto_index=True,
            expand_graph=False
        )

        with patch("vault_cli._store", return_value=mock_store):
            result = vault_cli.cmd_search(args)

        # Check formatted lines
        hit_line1 = next((line for line in result.lines if "Backprop.md" in line), None)
        self.assertIsNotNone(hit_line1)
        self.assertIn("[Cluster: Deep Learning]", hit_line1)
        self.assertIn("1. [[20_Concepts/Backprop.md]] (Relevance: 88%) [Cluster: Deep Learning]", hit_line1)

        hit_line2 = next((line for line in result.lines if "Unclustered.md" in line), None)
        self.assertIsNotNone(hit_line2)
        self.assertNotIn("[Cluster:", hit_line2)
        self.assertEqual(hit_line2, "2. [[20_Concepts/Unclustered.md]] (Relevance: 75%)")

    def test_cmd_search_fallback_when_cluster_file_missing(self):
        mock_hit = MagicMock()
        mock_hit.doc_path = "20_Concepts/Note.md"
        mock_hit.header_path = "Root"
        mock_hit.score = 0.90
        mock_hit.line_start = 1
        mock_hit.excerpt = "Excerpt"

        mock_store = MagicMock()
        mock_store.search.return_value = [mock_hit]

        args = Namespace(
            vault=str(self.vault_path),
            query="test",
            top_k=5,
            min_score=0.25,
            no_auto_index=True,
            expand_graph=False
        )

        with patch("vault_cli._store", return_value=mock_store):
            result = vault_cli.cmd_search(args)

        hit_line = next((line for line in result.lines if "Note.md" in line), None)
        self.assertIsNotNone(hit_line)
        self.assertEqual(hit_line, "1. [[20_Concepts/Note.md]] (Relevance: 90%)")


if __name__ == "__main__":
    unittest.main()
