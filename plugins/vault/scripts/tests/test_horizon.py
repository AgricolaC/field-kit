#!/usr/bin/env python3
"""
test_horizon.py —— Unit tests for the deterministic local-first Horizon Engine.
"""

import datetime
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

# Set up imports from parent directory
SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import horizon


class TestHorizonEngine(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="test_horizon_")
        self.vault_path = Path(self.tmp_dir)

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_date_and_cadence_helpers(self):
        self.assertEqual(horizon.parse_date("2026-09-14"), datetime.date(2026, 9, 14))
        self.assertIsNone(horizon.parse_date("invalid-date"))

        self.assertEqual(horizon.parse_cadence("14d"), 14)
        self.assertEqual(horizon.parse_cadence("7"), 7)
        self.assertEqual(horizon.parse_cadence(30), 30)

        self.assertEqual(horizon.parse_birthday_md("11-04"), (11, 4))
        self.assertEqual(horizon.parse_birthday_md("1995-11-04"), (11, 4))

    def test_scan_horizon_detection(self):
        ref_date = datetime.date(2026, 9, 14)

        # Create subdirectories
        acad_dir = self.vault_path / "30_Academic Operations" / "PoliTO"
        acad_dir.mkdir(parents=True)
        pers_dir = self.vault_path / "50_Personal" / "People"
        pers_dir.mkdir(parents=True)
        proj_dir = self.vault_path / "60_Projects" / "sleep"
        proj_dir.mkdir(parents=True)

        # 1. PoliTO note with target date in 10 days and milestone in 5 days
        (acad_dir / "PURSUIT.md").write_text("""---
type: pursuit
status: active
target-date: 2026-09-24
milestones:
  - date: 2026-09-19
    event: "Derivation Complete"
---
# PoliTO Exam Sprint
Body
""", encoding="utf-8")

        # 2. Sleep note with target date in 12 days
        (proj_dir / "PURSUIT.md").write_text("""---
type: pursuit
domain: biogenic
status: active
target-date: 2026-09-26
---
# Sleep Stabilization
Body
""", encoding="utf-8")

        # 3. Inactive/frozen pursuit that should be ignored for target-date
        (acad_dir / "OLD_PURSUIT.md").write_text("""---
type: pursuit
status: done
target-date: 2026-09-18
---
# Old Finished Pursuit
Body
""", encoding="utf-8")

        # 4. Far future deadline (> 14 days)
        (proj_dir / "FAR_FUTURE.md").write_text("""---
type: pursuit
status: active
target-date: 2026-11-15
---
# Far Future Goal
Body
""", encoding="utf-8")

        # 5. Person with contact cadence overdue and upcoming birthday
        (pers_dir / "Sertan Akgul.md").write_text("""---
type: person
birthday: 09-22
cadence: 14d
last-contact: 2026-08-25
---
# Sertan Akgul
Friend
""", encoding="utf-8")

        # Run scan with 14-day window
        result = horizon.scan_horizon(self.vault_path, days=14, reference_date=ref_date)

        # Verify deadlines
        deadline_titles = [d["title"] for d in result["deadlines"]]
        self.assertIn("PoliTO Exam Sprint", deadline_titles)
        self.assertIn("Sleep Stabilization", deadline_titles)
        self.assertNotIn("Old Finished Pursuit", deadline_titles)
        self.assertNotIn("Far Future Goal", deadline_titles)

        # Verify milestones
        self.assertEqual(len(result["milestones"]), 1)
        self.assertEqual(result["milestones"][0]["event"], "Derivation Complete")
        self.assertEqual(result["milestones"][0]["days_remaining"], 5)

        # Verify birthdays (Sept 22 is in 8 days from Sept 14)
        self.assertEqual(len(result["birthdays"]), 1)
        self.assertEqual(result["birthdays"][0]["name"], "Sertan Akgul")
        self.assertEqual(result["birthdays"][0]["days_remaining"], 8)

        # Verify social pings (20 days since Aug 25; cadence 14d -> 6 days overdue)
        self.assertEqual(len(result["social_pings"]), 1)
        sp = result["social_pings"][0]
        self.assertEqual(sp["name"], "Sertan Akgul")
        self.assertTrue(sp["is_overdue"])
        self.assertEqual(sp["elapsed_days"], 20)
        self.assertEqual(sp["overdue_days"], 6)

        # Verify Markdown formatting
        md_text = horizon.format_markdown(result)
        self.assertIn("Horizon Radar — 2026-09-14", md_text)
        self.assertIn("PoliTO Exam Sprint", md_text)
        self.assertIn("Derivation Complete", md_text)
        self.assertIn("Sertan Akgul", md_text)
        self.assertIn("Birthday", md_text)

    def test_compute_horizon_regime(self):
        self.assertEqual(horizon.compute_horizon_regime(None), "open")
        self.assertEqual(horizon.compute_horizon_regime(0), "expired")
        self.assertEqual(horizon.compute_horizon_regime(-5), "expired")
        self.assertEqual(horizon.compute_horizon_regime(1), "sprint")
        self.assertEqual(horizon.compute_horizon_regime(14), "sprint")
        self.assertEqual(horizon.compute_horizon_regime(15), "campaign")
        self.assertEqual(horizon.compute_horizon_regime(60), "campaign")

    def test_deadline_regime_labeling(self):
        sub = self.vault_path / "60_Projects"
        sub.mkdir(parents=True)
        (sub / "proj.md").write_text("""---
target-date: 2026-09-20
status: active
---
# Sprint Project
""", encoding="utf-8")
        result = horizon.scan_horizon(self.vault_path, days=14, reference_date=datetime.date(2026, 9, 14))
        self.assertEqual(len(result["deadlines"]), 1)
        self.assertEqual(result["deadlines"][0]["regime"], "sprint")
        md = horizon.format_markdown(result)
        self.assertIn("[sprint]", md)

    def test_speed_benchmark(self):
        # Create 100 mock files
        sub = self.vault_path / "30_Academic Operations"
        sub.mkdir(parents=True)
        for i in range(100):
            (sub / f"note_{i}.md").write_text(f"""---
target-date: 2026-09-{15 + (i % 10):02d}
status: active
---
# Note {i}
Content
""", encoding="utf-8")

        result = horizon.scan_horizon(self.vault_path, days=14, reference_date=datetime.date(2026, 9, 14))
        self.assertEqual(result["scanned_files"], 100)
        self.assertLess(result["duration_ms"], 200.0)


if __name__ == "__main__":
    unittest.main()
