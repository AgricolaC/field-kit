#!/usr/bin/env python3
"""
test_graph_visualizer.py —— Tests for self-contained D3.js knowledge graph visualizer.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS_DIR))

from graph_visualizer import (
    _string_to_color,
    build_graph_view_model,
    generate_html_visualization,
    export_html_visualization,
)


class TestGraphVisualizer(unittest.TestCase):
    def test_string_to_color_deterministic(self):
        c1 = _string_to_color("transformer")
        c2 = _string_to_color("transformer")
        c3 = _string_to_color("attention")

        self.assertTrue(c1.startswith("#"))
        self.assertEqual(len(c1), 7)
        self.assertEqual(c1, c2, "Same label must produce identical color")
        self.assertNotEqual(c1, c3, "Different labels should produce distinct colors")

    def test_build_graph_view_model(self):
        kg_data = {
            "nodes": ["20_Concepts/Transformer.md", "20_Concepts/Attention.md", "20_Concepts/BERT.md"],
            "edges": [
                {"from": "20_Concepts/Transformer.md", "to": "20_Concepts/Attention.md", "type": "mentions", "weight": 1.0},
                {"from": "20_Concepts/BERT.md", "to": "20_Concepts/Transformer.md", "type": "similar", "weight": 0.85},
            ]
        }
        clusters = [
            {
                "id": 0,
                "name": "nlp-models",
                "docs": ["20_Concepts/Transformer.md", "20_Concepts/BERT.md"],
                "size": 2,
            }
        ]

        vm = build_graph_view_model(kg_data, clusters_data=clusters)

        self.assertIn("nodes", vm)
        self.assertIn("links", vm)
        self.assertIn("stats", vm)

        self.assertEqual(len(vm["nodes"]), 3)
        self.assertEqual(len(vm["links"]), 2)
        self.assertEqual(vm["stats"]["node_count"], 3)
        self.assertEqual(vm["stats"]["edge_count"], 2)

        # Check node degrees
        nodes_by_id = {n["id"]: n for n in vm["nodes"]}
        t_node = nodes_by_id["20_Concepts/Transformer.md"]
        self.assertEqual(t_node["label"], "Transformer")
        self.assertEqual(t_node["community"], 0)
        self.assertEqual(t_node["community_name"], "nlp-models")
        self.assertEqual(t_node["out_degree"], 1)
        self.assertEqual(t_node["in_degree"], 1)
        self.assertEqual(t_node["degree"], 2)

        a_node = nodes_by_id["20_Concepts/Attention.md"]
        self.assertIsNone(a_node["community"])
        self.assertEqual(a_node["in_degree"], 1)
        self.assertEqual(a_node["out_degree"], 0)

    def test_generate_html_visualization(self):
        vm = {
            "nodes": [
                {"id": "NoteA.md", "label": "NoteA", "community": 0, "community_name": "Core", "color": "#123456", "degree": 1, "in_degree": 0, "out_degree": 1}
            ],
            "links": [
                {"source": "NoteA.md", "target": "NoteB.md", "type": "mentions", "weight": 1.0, "color": "#654321"}
            ],
            "stats": {"node_count": 1, "edge_count": 1, "cluster_count": 1},
            "clusters": [{"id": 0, "name": "Core", "docs": ["NoteA.md"], "size": 1}]
        }

        html = generate_html_visualization(vm)

        self.assertIn("<!DOCTYPE html>", html)
        self.assertIn('<script id="viz-data" type="application/json">', html)
        self.assertIn('"NoteA.md"', html)
        self.assertIn('sidebar', html.lower())
        self.assertIn('search', html.lower())
        self.assertIn('d3', html.lower())
        # F-01: No client-side python Path references in JS
        self.assertNotIn("Path(", html)
        # F-03: Offline fallback renders links and search listeners
        self.assertIn("fallbackLinks", html)
        self.assertIn("fallbackNodes", html)
        # Security: No row.innerHTML injection
        self.assertNotIn("row.innerHTML", html)
        self.assertIn("tdTarget.textContent = targetLabel", html)

    def test_generate_html_visualization_xss_protection(self):
        vm = {
            "nodes": [
                {
                    "id": "Exploit</script><script>alert('xss')</script>.md",
                    "label": "Exploit </script>",
                    "community": 0,
                    "community_name": "Cluster</script>",
                    "color": "#123456",
                    "degree": 0,
                    "in_degree": 0,
                    "out_degree": 0,
                }
            ],
            "links": [],
            "stats": {"node_count": 1, "edge_count": 0, "cluster_count": 1},
            "clusters": []
        }
        html = generate_html_visualization(vm)
        # Extract viz-data block
        start_marker = '<script id="viz-data" type="application/json">\n'
        end_marker = '\n    </script>'
        start_idx = html.index(start_marker) + len(start_marker)
        end_idx = html.index(end_marker, start_idx)
        json_str = html[start_idx:end_idx]

        # Ensure no unescaped </script> inside the script tag block
        self.assertNotIn("</script>", json_str)
        self.assertIn(r"<\/script>", json_str)

        # Ensure json.loads parses escaped slash cleanly
        parsed = json.loads(json_str)
        self.assertEqual(parsed["nodes"][0]["label"], "Exploit </script>")
        self.assertEqual(parsed["nodes"][0]["id"], "Exploit</script><script>alert('xss')</script>.md")

    def test_export_html_visualization(self):
        with tempfile.TemporaryDirectory() as td:
            out_file = Path(td) / "export" / "graph.html"
            kg_data = {
                "nodes": ["A.md", "B.md"],
                "edges": [{"from": "A.md", "to": "B.md", "type": "mentions", "weight": 1.0}]
            }

            exported = export_html_visualization(kg_data, out_file)
            self.assertEqual(exported, out_file.resolve())
            self.assertTrue(out_file.exists())
            content = out_file.read_text(encoding="utf-8")
            self.assertIn("<!DOCTYPE html>", content)
            self.assertIn('"A.md"', content)

    def test_cli_graph_html(self):
        with tempfile.TemporaryDirectory() as td:
            vault_dir = Path(td) / "vault"
            vault_dir.mkdir()
            (vault_dir / ".obsidian").mkdir()
            (vault_dir / ".understory").mkdir()

            (vault_dir / "Alpha.md").write_text("# Alpha\nLinks to [[Beta]].\n", encoding="utf-8")
            (vault_dir / "Beta.md").write_text("# Beta\nLinks to [[Alpha]].\n", encoding="utf-8")

            cli_p = str(SCRIPTS_DIR / "vault_cli.py")

            # 1. Index vault
            res_idx = subprocess.run(
                [sys.executable, cli_p, "index", "--vault", str(vault_dir)],
                capture_output=True, text=True
            )
            self.assertEqual(res_idx.returncode, 0, res_idx.stderr)

            # 2. Run graph with --html
            html_out = vault_dir / ".understory" / "test_graph.html"
            res_graph = subprocess.run(
                [sys.executable, cli_p, "graph", "--vault", str(vault_dir), "--html", str(html_out), "--json"],
                capture_output=True, text=True
            )
            self.assertEqual(res_graph.returncode, 0, res_graph.stderr)
            data = json.loads(res_graph.stdout)
            self.assertIn("html_export", data)
            self.assertEqual(Path(data["html_export"]).resolve(), html_out.resolve())
            self.assertTrue(html_out.exists())

            # Verify HTML contains nodes
            html_text = html_out.read_text(encoding="utf-8")
            self.assertIn("Alpha", html_text)
            self.assertIn("Beta", html_text)


if __name__ == "__main__":
    unittest.main()

