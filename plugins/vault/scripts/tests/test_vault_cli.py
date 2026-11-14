#!/usr/bin/env python3
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
CLI_PATH = SCRIPTS_DIR / "vault_cli.py"

class TestVaultCLI(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.vault_dir = Path(self.temp_dir.name) / "vault"
        self.vault_dir.mkdir()
        (self.vault_dir / ".obsidian").mkdir()

        # Create note
        note = self.vault_dir / "reinforcement_learning.md"
        note.write_text("""---
tags: [rl, ai]
---
# Policy Gradient Methods

Policy gradient methods optimize the parameters of a policy directly using gradient ascent on expected return.
Reward shaping helps guide exploration in sparse reward environments.
See [[MarkovDecisionProcess]].
""", encoding="utf-8")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_cli_index_and_json_search(self):
        # 1. Test indexing
        res_idx = subprocess.run(
            [sys.executable, str(CLI_PATH), "index", "--vault", str(self.vault_dir)],
            capture_output=True,
            text=True
        )
        self.assertEqual(res_idx.returncode, 0)
        self.assertIn("Vault indexed in", res_idx.stdout)

        # 2. Test JSON search
        res_search = subprocess.run(
            [sys.executable, str(CLI_PATH), "search", "actor critic reward optimization", "--vault", str(self.vault_dir), "--json"],
            capture_output=True,
            text=True
        )
        self.assertEqual(res_search.returncode, 0)
        data = json.loads(res_search.stdout)
        self.assertIn("hits", data)
        self.assertTrue(len(data["hits"]) > 0)
        self.assertEqual(data["hits"][0]["doc_path"], "reinforcement_learning.md")
        self.assertGreater(data["hits"][0]["score"], 0.4)

    def test_cli_search_expand_graph(self):
        # Create backlink note
        backlink_note = self.vault_dir / "actor_critic.md"
        backlink_note.write_text("# Actor Critic\nLinks to [[reinforcement_learning]].\n", encoding="utf-8")

        # Search with --expand-graph --json
        res_json = subprocess.run(
            [sys.executable, str(CLI_PATH), "search", "policy gradient", "--vault", str(self.vault_dir), "--expand-graph", "--json"],
            capture_output=True,
            text=True
        )
        self.assertEqual(res_json.returncode, 0, res_json.stderr)
        data = json.loads(res_json.stdout)
        self.assertIn("hits", data)
        self.assertIn("graph_context", data)
        self.assertIn("reinforcement_learning.md", data["graph_context"])
        rl_ctx = data["graph_context"]["reinforcement_learning.md"]
        self.assertIn("MarkovDecisionProcess", rl_ctx["outgoing"])
        self.assertIn("actor_critic", rl_ctx["incoming"])

        # Search with --expand-graph in terminal format
        res_term = subprocess.run(
            [sys.executable, str(CLI_PATH), "search", "policy gradient", "--vault", str(self.vault_dir), "--expand-graph"],
            capture_output=True,
            text=True
        )
        self.assertEqual(res_term.returncode, 0, res_term.stderr)
        self.assertIn("Outgoing references:", res_term.stdout)
        self.assertIn("Incoming backlinks:", res_term.stdout)


    def test_cli_provenance(self):
        note_file = self.vault_dir / "reinforcement_learning.md"
        res_prov = subprocess.run(
            [
                sys.executable, str(CLI_PATH), "provenance", str(note_file),
                "--agent", "agy",
                "--session", "sess-test-888",
                "--note", "[[2026-08-23_Session]]",
                "--summary", "Explain policy gradients"
            ],
            capture_output=True,
            text=True
        )
        self.assertEqual(res_prov.returncode, 0)
        self.assertIn("Attached provenance to reinforcement_learning.md", res_prov.stdout)

        content = note_file.read_text(encoding="utf-8")
        self.assertIn("provenance:", content)
        self.assertIn("agent: agy", content)
        self.assertIn("sess-test-888", content)

class TestIngestVaultResolution(unittest.TestCase):
    def test_ingest_outside_vault_with_output_dir_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            source = tmp_path / "note.txt"
            source.write_text("Sample body text for ingestion.\n", encoding="utf-8")
            out_dir = tmp_path / "staging"

            # No .obsidian or .understory exists anywhere above tmp_path.
            result = subprocess.run(
                [sys.executable, str(CLI_PATH), "ingest", str(source),
                 "-o", str(out_dir), "--no-index", "--json"],
                cwd=tmp, capture_output=True, text=True,
            )
            self.assertEqual(
                result.returncode, 0,
                msg=f"exited {result.returncode} despite -o being given: {result.stderr}")

    def test_cli_today_and_debrief(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault_dir = Path(tmp) / "vault"
            vault_dir.mkdir()
            (vault_dir / ".obsidian").mkdir()
            (vault_dir / "30_Academic Operations" / "PoliTO").mkdir(parents=True, exist_ok=True)
            (vault_dir / "50_Personal" / "People").mkdir(parents=True, exist_ok=True)
            (vault_dir / "60_Projects" / "sleep").mkdir(parents=True, exist_ok=True)

            (vault_dir / "60_Projects" / "sleep" / "PURSUIT.md").write_text("""---
type: pursuit
domain: biogenic
status: active
target-date: 2026-09-30
milestones:
  - date: 2026-09-21
    event: "Week 1 Review"
---
# Sleep Stabilization
- [ ] Week 1 Review
""", encoding="utf-8")

            (vault_dir / "00_Life_Atlas.md").write_text("""# Life Atlas
## I. Active Focal Roster
| Category | Pursuit / Commitment | Target Date | Active Intervention / Focus |
|---|---|---|---|
| Biogenic | [[60_Projects/sleep/PURSUIT\\|Sleep Stabilization]] | 2026-09-30 | Wind-down lock |
""", encoding="utf-8")

            res_today = subprocess.run(
                [
                    sys.executable, str(CLI_PATH), "today",
                    "--vault", str(vault_dir),
                    "--date", "2026-09-15",
                    "--vitality-physical", "4.5",
                    "--vitality-mental", "3.5",
                    "--waking", "08:15",
                    "--json",
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(res_today.returncode, 0, msg=res_today.stderr)
            data_today = json.loads(res_today.stdout)
            self.assertEqual(data_today["status"], "active")
            self.assertEqual(data_today["date"], "2026-09-15")

            cockpit_path = Path(data_today["path"])
            self.assertTrue(cockpit_path.exists())
            cockpit_text = cockpit_path.read_text(encoding="utf-8")
            self.assertIn("Daily Cockpit — 2026-09-15", cockpit_text)
            self.assertIn("4.5/5 physical", cockpit_text)
            self.assertIn("Sleep Stabilization", cockpit_text)
            self.assertIn("Week 1 Review", cockpit_text)

            res_debrief = subprocess.run(
                [
                    sys.executable, str(CLI_PATH), "debrief",
                    "--vault", str(vault_dir),
                    "--date", "2026-09-15",
                    "--completed", "All modules reviewed",
                    "--learnings", "Great energy morning",
                    "--pursuit", "60_Projects/sleep/PURSUIT.md",
                    "--milestone", "Week 1 Review",
                    "--json",
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(res_debrief.returncode, 0, msg=res_debrief.stderr)
            data_debrief = json.loads(res_debrief.stdout)
            self.assertEqual(data_debrief["status"], "frozen")

            sealed_text = cockpit_path.read_text(encoding="utf-8")
            self.assertIn("status: frozen", sealed_text)
            self.assertIn("Evening Debrief", sealed_text)
            self.assertIn("All modules reviewed", sealed_text)

            sleep_text = (vault_dir / "60_Projects" / "sleep" / "PURSUIT.md").read_text(encoding="utf-8")
            self.assertIn("- [x] Week 1 Review", sleep_text)


if __name__ == "__main__":
    unittest.main()
