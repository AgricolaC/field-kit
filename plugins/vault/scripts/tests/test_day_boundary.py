#!/usr/bin/env python3
"""
test_day_boundary.py —— Unit tests for DayBoundaryEngine.

Tests:
- Scaffolding today's note in 40_Journal/
- Overwrite with force=True
- Refuse overwrite with force=False
- Horizon deadline integration
- Debrief sealing: changes status from active to frozen
- Milestone toggle in PURSUIT.md (- [ ] to - [x] and YAML event)
- Missing cockpit error handling
- Life Atlas Active Focal Roster extraction
"""

import shutil
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from day_boundary import CockpitNotFoundError, DayBoundaryEngine, DayBoundaryError


class TestDayBoundaryEngine(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="test_day_boundary_")
        self.vault = Path(self.tmp_dir)
        (self.vault / ".obsidian").mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_scaffold_today_creates_journal_note(self):
        res = DayBoundaryEngine.scaffold_today(
            vault=self.vault,
            target_date="2026-09-15",
            vitality_physical=4.5,
            vitality_mental=3.5,
            waking="07:45",
        )
        self.assertEqual(res["status"], "active")
        self.assertEqual(res["date"], "2026-09-15")
        cockpit_path = Path(res["path"])
        self.assertTrue(cockpit_path.exists())

        content = cockpit_path.read_text(encoding="utf-8")
        self.assertIn("type: daily-cockpit", content)
        self.assertIn("status: active", content)
        self.assertIn("physical: 4.5", content)
        self.assertIn("mental: 3.5", content)
        self.assertIn("07:45", content)
        self.assertIn("4.5/5 physical, 3.5/5 mental.", content)
        self.assertIn("## 1. Biological Ground Truth", content)
        self.assertIn("## 5. Daily Deliverables & Focus", content)
        self.assertTrue(len(res["lines"]) > 0)

    def test_refuse_overwrite_with_force_false(self):
        res1 = DayBoundaryEngine.scaffold_today(
            vault=self.vault,
            target_date="2026-09-15",
            vitality_physical=4.0,
            force=False,
        )
        self.assertEqual(res1["status"], "active")

        # Second scaffold without force
        res2 = DayBoundaryEngine.scaffold_today(
            vault=self.vault,
            target_date="2026-09-15",
            vitality_physical=2.0,
            force=False,
        )
        self.assertEqual(res2["status"], "existing")
        cockpit_path = Path(res2["path"])
        content = cockpit_path.read_text(encoding="utf-8")
        self.assertIn("physical: 4.0", content)
        self.assertNotIn("physical: 2.0", content)

    def test_overwrite_with_force_true(self):
        DayBoundaryEngine.scaffold_today(
            vault=self.vault,
            target_date="2026-09-15",
            vitality_physical=4.0,
            force=False,
        )

        res = DayBoundaryEngine.scaffold_today(
            vault=self.vault,
            target_date="2026-09-15",
            vitality_physical=2.0,
            force=True,
        )
        self.assertEqual(res["status"], "active")
        cockpit_path = Path(res["path"])
        content = cockpit_path.read_text(encoding="utf-8")
        self.assertIn("physical: 2.0", content)

    def test_horizon_deadline_integration(self):
        proj_dir = self.vault / "60_Projects" / "sleep"
        proj_dir.mkdir(parents=True, exist_ok=True)
        (proj_dir / "PURSUIT.md").write_text(
            """---
type: pursuit
domain: biogenic
status: active
target-date: 2026-09-22
milestones:
  - date: 2026-09-18
    event: "Baseline Measurement Complete"
---
# Sleep Stabilization
- [ ] Baseline Measurement Complete
""",
            encoding="utf-8",
        )

        res = DayBoundaryEngine.scaffold_today(
            vault=self.vault,
            target_date="2026-09-15",
        )
        self.assertGreater(res["combined_events"], 0)
        cockpit_path = Path(res["path"])
        content = cockpit_path.read_text(encoding="utf-8")
        self.assertIn("Baseline Measurement Complete", content)
        self.assertIn("Target Deadline", content)

    def test_debrief_sealing_changes_status_from_active_to_frozen(self):
        DayBoundaryEngine.scaffold_today(
            vault=self.vault,
            target_date="2026-09-15",
        )

        res = DayBoundaryEngine.seal_debrief(
            vault=self.vault,
            target_date="2026-09-15",
            completed="Ticket 3 completed",
            learnings="Extracted day_boundary cleanly",
        )
        self.assertEqual(res["status"], "frozen")
        self.assertEqual(res["date"], "2026-09-15")

        cockpit_path = Path(res["path"])
        content = cockpit_path.read_text(encoding="utf-8")
        self.assertIn("status: frozen", content)
        self.assertNotIn("status: active", content)
        self.assertIn("## 7. Evening Debrief", content)
        self.assertIn("Ticket 3 completed", content)
        self.assertIn("Extracted day_boundary cleanly", content)

    def test_milestone_toggle_markdown_checkbox(self):
        proj_dir = self.vault / "60_Projects" / "sleep"
        proj_dir.mkdir(parents=True, exist_ok=True)
        pursuit_file = proj_dir / "PURSUIT.md"
        pursuit_file.write_text(
            """---
type: pursuit
domain: biogenic
status: active
target-date: 2026-09-30
---
# Sleep Stabilization
- [ ] Week 1 Review
- [ ] Week 2 Review
""",
            encoding="utf-8",
        )

        DayBoundaryEngine.scaffold_today(
            vault=self.vault,
            target_date="2026-09-15",
        )

        res = DayBoundaryEngine.seal_debrief(
            vault=self.vault,
            target_date="2026-09-15",
            pursuit="60_Projects/sleep/PURSUIT.md",
            milestone="Week 1 Review",
        )
        self.assertIsNotNone(res["pursuit_updated"])
        p_text = pursuit_file.read_text(encoding="utf-8")
        self.assertIn("- [x] Week 1 Review", p_text)
        self.assertIn("- [ ] Week 2 Review", p_text)

    def test_milestone_toggle_yaml_event(self):
        proj_dir = self.vault / "30_Academic Operations" / "PoliTO"
        proj_dir.mkdir(parents=True, exist_ok=True)
        pursuit_file = proj_dir / "PURSUIT.md"
        pursuit_file.write_text(
            """---
type: pursuit
status: active
milestones:
  - date: 2026-09-20
    event: "Derivation Check"
---
# PoliTO Exam Sprint
""",
            encoding="utf-8",
        )

        DayBoundaryEngine.scaffold_today(
            vault=self.vault,
            target_date="2026-09-15",
        )

        res = DayBoundaryEngine.seal_debrief(
            vault=self.vault,
            target_date="2026-09-15",
            pursuit="PoliTO",
            milestone="Derivation Check",
        )
        self.assertIsNotNone(res["pursuit_updated"])
        p_text = pursuit_file.read_text(encoding="utf-8")
        self.assertIn("done: true", p_text)

    def test_debrief_missing_cockpit_raises_error(self):
        with self.assertRaises(CockpitNotFoundError):
            DayBoundaryEngine.seal_debrief(
                vault=self.vault,
                target_date="2026-09-15",
            )

    def test_life_atlas_roster_extraction(self):
        atlas = self.vault / "00_Life_Atlas.md"
        atlas.write_text(
            """# Life Atlas
## I. Active Focal Roster
| Category | Pursuit / Commitment | Target Date | Active Intervention / Focus |
|---|---|---|---|
| Biogenic | [[60_Projects/sleep/PURSUIT\\|Sleep Stabilization]] | 2026-09-30 | Wind-down lock |
| Technical | [[60_Projects/field-kit/PURSUIT\\|field-kit Workbench]] | 2026-10-01 | Architecture deepening |
""",
            encoding="utf-8",
        )

        res = DayBoundaryEngine.scaffold_today(
            vault=self.vault,
            target_date="2026-09-15",
        )
        content = Path(res["path"]).read_text(encoding="utf-8")
        self.assertIn("- **Biogenic**: [[60_Projects/sleep/PURSUIT|Sleep Stabilization]] — Wind-down lock", content)
        self.assertIn("- **Technical**: [[60_Projects/field-kit/PURSUIT|field-kit Workbench]] — Architecture deepening", content)

    def test_atlas_without_a_roster_yields_one_neutral_line(self):
        expected = ['- _No active pursuits found. Add rows to the "## I. Active Focal Roster" table in 00_Life_Atlas.md._']
        self.assertEqual(DayBoundaryEngine.parse_life_atlas_roster(self.vault), expected)
        (self.vault / "00_Life_Atlas.md").write_text("# Life Atlas\n## II. Horizons\nNothing here.\n", encoding="utf-8")
        self.assertEqual(DayBoundaryEngine.parse_life_atlas_roster(self.vault), expected)

    def test_sync_life_atlas_fallback_updates_block_and_preserves_bounds(self):
        proj_dir = self.vault / "60_Projects" / "sleep"
        proj_dir.mkdir(parents=True, exist_ok=True)
        (proj_dir / "PURSUIT.md").write_text(
            """---
type: pursuit
domain: biogenic
status: active
target-date: 2026-09-20
---
# Sleep Stabilization
- [ ] Stabilize sleep window [due:: 2026-09-18]
""",
            encoding="utf-8",
        )

        atlas = self.vault / "00_Life_Atlas.md"
        atlas.write_text(
            """# Life Atlas
## ⚡ Life HQ Horizon Cockpit
```dataviewjs
dv.pages();
```

<!-- LIFE_HQ_START -->
Initial stale fallback
<!-- LIFE_HQ_END -->

---

## I. Active Focal Roster
| Category | Pursuit / Commitment | Target Date | Active Intervention / Focus |
|---|---|---|---|
| Biogenic | [[60_Projects/sleep/PURSUIT\\|Sleep Stabilization]] | 2026-09-30 | Wind-down lock |
""",
            encoding="utf-8",
        )

        res = DayBoundaryEngine.sync_life_atlas_fallback(
            vault=self.vault, ref_date=date(2026, 9, 15)
        )
        self.assertEqual(res["status"], "synced")
        self.assertEqual(res["date"], "2026-09-15")
        self.assertGreater(res["items_count"], 0)

        new_text = atlas.read_text(encoding="utf-8")
        self.assertIn("<!-- LIFE_HQ_START -->", new_text)
        self.assertIn("<!-- LIFE_HQ_END -->", new_text)
        self.assertNotIn("Initial stale fallback", new_text)
        self.assertIn("> [!note]- 📋 Headless Horizon Snapshot (Updated: 2026-09-15)", new_text)
        self.assertIn("Stabilize sleep window", new_text)
        self.assertIn("## I. Active Focal Roster", new_text)

        # Confirm roster parsing remains 100% operational
        roster = DayBoundaryEngine.parse_life_atlas_roster(self.vault)
        self.assertEqual(len(roster), 1)
        self.assertIn("Sleep Stabilization", roster[0])

    def test_sync_life_atlas_fallback_handles_missing_or_corrupt_markers(self):
        # 1. Missing markers
        atlas = self.vault / "00_Life_Atlas.md"
        atlas.write_text("# Life Atlas with no markers\n", encoding="utf-8")
        res = DayBoundaryEngine.sync_life_atlas_fallback(vault=self.vault)
        self.assertEqual(res["status"], "warning")
        self.assertIn("Boundary markers", res["reason"])
        self.assertEqual(atlas.read_text(encoding="utf-8"), "# Life Atlas with no markers\n")

        # 2. Inverted markers
        atlas.write_text("<!-- LIFE_HQ_END -->\n<!-- LIFE_HQ_START -->\n", encoding="utf-8")
        res2 = DayBoundaryEngine.sync_life_atlas_fallback(vault=self.vault)
        self.assertEqual(res2["status"], "warning")

        # 3. Duplicate markers
        atlas.write_text("<!-- LIFE_HQ_START -->\n<!-- LIFE_HQ_START -->\n<!-- LIFE_HQ_END -->\n", encoding="utf-8")
        res_dup = DayBoundaryEngine.sync_life_atlas_fallback(vault=self.vault)
        self.assertEqual(res_dup["status"], "warning")
        self.assertIn("Boundary markers", res_dup["reason"])

        # 4. Missing file
        atlas.unlink()
        res3 = DayBoundaryEngine.sync_life_atlas_fallback(vault=self.vault)
        self.assertEqual(res3["status"], "skipped")

    def test_parse_life_atlas_roster_supports_7_columns_and_unescaped_pipes(self):
        atlas = self.vault / "00_Life_Atlas.md"
        atlas.write_text(
            r"""# Life Atlas
## I. Active Focal Roster (Hard Cap: $\le 5$ Commitments)
| Category | Pursuit / Commitment | Target Date | Weekly Flow Drain | PPA Meaning (1-10) | Manageability (1-10) | Active Intervention / Immediate Lever |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **Biogenic** | [[60_Projects/sleep/PURSUIT | Sleep Stabilization]] | 2026-09-30 | 7h / wk | 9.0 | 7.5 | Circadian walkback |
| **Academic** | [[30_Academic Operations/PoliTO/PURSUIT\|PoliTO Exam Sprint]] | 2027-02-15 | 18h / wk | 8.5 | 8.0 | Exam window focus |
""",
            encoding="utf-8",
        )
        roster = DayBoundaryEngine.parse_life_atlas_roster(self.vault)
        self.assertEqual(len(roster), 2)
        self.assertEqual(
            roster[0],
            "- **Biogenic**: [[60_Projects/sleep/PURSUIT|Sleep Stabilization]] — Circadian walkback",
        )
        self.assertEqual(
            roster[1],
            "- **Academic**: [[30_Academic Operations/PoliTO/PURSUIT|PoliTO Exam Sprint]] — Exam window focus",
        )

    def test_scaffold_today_automatically_updates_life_atlas_fallback(self):
        atlas = self.vault / "00_Life_Atlas.md"
        atlas.write_text(
            """# Life Atlas
<!-- LIFE_HQ_START -->
stale content
<!-- LIFE_HQ_END -->

## I. Active Focal Roster
| Category | Pursuit / Commitment | Target Date | Active Intervention / Focus |
|---|---|---|---|
| Biogenic | [[60_Projects/sleep/PURSUIT\\|Sleep Stabilization]] | 2026-09-30 | Wind-down lock |
""",
            encoding="utf-8",
        )

        res = DayBoundaryEngine.scaffold_today(
            vault=self.vault,
            target_date="2026-09-15",
        )
        self.assertEqual(res["status"], "active")
        self.assertIn("fallback_sync", res)
        self.assertEqual(res["fallback_sync"]["status"], "synced")

        atlas_text = atlas.read_text(encoding="utf-8")
        self.assertNotIn("stale content", atlas_text)
        self.assertIn("Updated: 2026-09-15", atlas_text)


if __name__ == "__main__":
    unittest.main()

