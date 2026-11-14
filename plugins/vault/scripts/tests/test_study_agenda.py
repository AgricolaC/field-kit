"""tests/test_study_agenda.py —— Unit tests for study.agenda."""

import datetime
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from study.agenda import (
    NoteIndex,
    build_note_index,
    checkpoint_horizon,
    effective_weight,
    find_pursuits,
    item_in_scope,
    load_agenda,
    load_checkpoints,
    load_tilt,
    load_weekly_weights,
)
from study.params import DEFAULT_PARAMS, StudyParams
from study.types import Agenda, Checkpoint, Item


class TestStudyAgenda(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.vault = Path(self.tmp.name)

        # Setup directory structure
        (self.vault / "20_Concepts" / "Statistics").mkdir(parents=True)
        (self.vault / "30_Academic Operations" / "GRE").mkdir(parents=True)
        (self.vault / "30_Academic Operations" / "ArchivedPursuit").mkdir(parents=True)
        (self.vault / "40_Journal").mkdir(parents=True)

        # Concept notes
        (self.vault / "20_Concepts" / "Statistics" / "MLE.md").write_text(
            "---\ntitle: Maximum Likelihood Estimation\n---\n# MLE\n"
        )
        (self.vault / "20_Concepts" / "Statistics" / "Probability.md").write_text(
            "---\ntitle: Probability\n---\n# Probability\n"
        )

        # Active Pursuit A: GRE
        gre_pursuit = """---
type: pursuit
pursuit-id: GRE-Prep
aliases: [GRE, ecai]
study-weight: 1.5
target-date: 2026-12-01
covers: ["[[MLE]]", "20_Concepts/Statistics"]
milestones:
  - date: 2026-11-20
    event: "Quant Invariants"
    covers: ["[[MLE|Maximum Likelihood]]", "20_Concepts/Statistics/Probability.md"]
    weight: 2.0
  - date: 2026-11-15
    event: "Unresolvable Scope"
    covers: ["[[NonExistentNote]]"]
    weight: 1.0
  - date: 2026-11-10
    event: "Milestone Done"
    status: done
    covers: ["[[MLE]]"]
  - date: 2026-11-25
    event: "No Covers Milestone"
    weight: 3.0
  - date: 2026-10-01
    event: "Passed Milestone"
    covers: ["[[MLE]]"]
---
# GRE
"""
        (self.vault / "30_Academic Operations" / "GRE" / "PURSUIT.md").write_text(gre_pursuit)

        # Active Pursuit B: Window milestone
        (self.vault / "30_Academic Operations" / "WindowProject").mkdir(parents=True)
        win_pursuit = """---
type: pursuit
pursuit-id: Window-Pursuit
milestones:
  - date: 2026-11-14
    until: 2026-11-23
    event: "GRE sitting window"
    covers: ["[[MLE]]"]
    weight: 1.0
---
# Window Pursuit
"""
        (self.vault / "30_Academic Operations" / "WindowProject" / "PURSUIT.md").write_text(win_pursuit)

        # Archived Pursuit
        archived_pursuit = """---
type: pursuit
pursuit-id: Archived-Project
status: archived
target-date: 2026-12-01
---
# Archived
"""
        (self.vault / "30_Academic Operations" / "ArchivedPursuit" / "PURSUIT.md").write_text(archived_pursuit)

        # Weekly cockpit note
        weekly_cockpit = """---
type: weekly-cockpit
date-start: 2026-11-01
date-end: 2026-11-07
study-weights:
  gre: 1.2
  unknown-project: 3.0
---
# Weekly Cockpit
"""
        (self.vault / "40_Journal" / "2026-W45.md").write_text(weekly_cockpit)

        # Daily note with study-tilt
        daily_note = """---
study-tilt: ecai
---
# Daily 2026-11-02
"""
        (self.vault / "40_Journal" / "2026-11-02.md").write_text(daily_note)

    def tearDown(self):
        self.tmp.cleanup()

    def test_note_index_resolve(self):
        index = build_note_index(self.vault)
        # Exact with and without .md
        self.assertEqual(index.resolve("20_Concepts/Statistics/MLE.md"), "20_Concepts/Statistics/MLE.md")
        self.assertEqual(index.resolve("20_Concepts/Statistics/MLE"), "20_Concepts/Statistics/MLE.md")
        # Wikilink with alias and heading
        self.assertEqual(index.resolve("[[MLE|Alias]]"), "20_Concepts/Statistics/MLE.md")
        self.assertEqual(index.resolve("[[MLE#Section]]"), "20_Concepts/Statistics/MLE.md")
        # Folder resolve
        self.assertEqual(index.resolve("20_Concepts/Statistics/"), "20_Concepts/Statistics")
        self.assertEqual(index.resolve("20_Concepts/Statistics"), "20_Concepts/Statistics")
        # Case-insensitive stem
        self.assertEqual(index.resolve("mle"), "20_Concepts/Statistics/MLE.md")
        # Non-existent
        self.assertIsNone(index.resolve("NonExistentNote"))

    def test_find_pursuits(self):
        pursuits = find_pursuits(self.vault)
        # Archived pursuit should be excluded
        p_ids = [p["pursuit_id"] for p in pursuits]
        self.assertIn("GRE-Prep", p_ids)
        self.assertIn("Window-Pursuit", p_ids)
        self.assertNotIn("Archived-Project", p_ids)

        gre_p = next(p for p in pursuits if p["pursuit_id"] == "GRE-Prep")
        self.assertIn("gre-prep", gre_p["keys"])
        self.assertIn("gre", gre_p["keys"])
        self.assertIn("ecai", gre_p["keys"])

    def test_checkpoint_horizon(self):
        ref_today = datetime.date(2026, 11, 2)
        # Single date in future
        cp_future = Checkpoint(
            pursuit_id="P",
            pursuit_path="P.md",
            event="Future",
            start=datetime.date(2026, 11, 10),
            end=None,
            covers=(),
        )
        self.assertEqual(checkpoint_horizon(cp_future, ref_today), datetime.date(2026, 11, 10))

        # Single date in past
        cp_past = Checkpoint(
            pursuit_id="P",
            pursuit_path="P.md",
            event="Past",
            start=datetime.date(2026, 10, 1),
            end=None,
            covers=(),
        )
        self.assertIsNone(checkpoint_horizon(cp_past, ref_today))

        # Window milestone: start 2026-11-14, end 2026-11-23
        cp_window = Checkpoint(
            pursuit_id="P",
            pursuit_path="P.md",
            event="Window",
            start=datetime.date(2026, 11, 14),
            end=datetime.date(2026, 11, 23),
            covers=(),
        )
        # Before window
        self.assertEqual(checkpoint_horizon(cp_window, datetime.date(2026, 11, 10)), datetime.date(2026, 11, 14))
        # On start date
        self.assertEqual(checkpoint_horizon(cp_window, datetime.date(2026, 11, 14)), datetime.date(2026, 11, 14))
        # Inside window
        self.assertEqual(checkpoint_horizon(cp_window, datetime.date(2026, 11, 18)), datetime.date(2026, 11, 23))
        # On end date
        self.assertEqual(checkpoint_horizon(cp_window, datetime.date(2026, 11, 23)), datetime.date(2026, 11, 23))
        # After end date
        self.assertIsNone(checkpoint_horizon(cp_window, datetime.date(2026, 11, 24)))

    def test_load_checkpoints(self):
        ref_date = datetime.date(2026, 11, 2)
        checkpoints, warnings = load_checkpoints(self.vault, ref_date)

        events = [cp.event for cp in checkpoints]
        # Active implicit checkpoint and Quant Invariants and Window milestone
        self.assertIn("GRE-Prep target", events)
        self.assertIn("Quant Invariants", events)
        self.assertIn("GRE sitting window", events)

        # Done milestone, no covers milestone, passed milestone should be omitted
        self.assertNotIn("Milestone Done", events)
        self.assertNotIn("No Covers Milestone", events)
        self.assertNotIn("Passed Milestone", events)

        # Check warnings
        self.assertTrue(any("cannot resolve covers entry" in w and "NonExistentNote" in w for w in warnings))
        self.assertTrue(any("checkpoint 'Passed Milestone' has passed" in w for w in warnings))

        # Check weights: GRE study-weight is 1.5, Quant Invariants milestone weight is 2.0 -> 3.0
        cp_qi = next(cp for cp in checkpoints if cp.event == "Quant Invariants")
        self.assertEqual(cp_qi.weight, 3.0)
        self.assertEqual(
            set(cp_qi.covers),
            {"20_Concepts/Statistics/MLE.md", "20_Concepts/Statistics/Probability.md"},
        )

        # Implicit target covers: folder + resolved pursuit covers
        cp_target = next(cp for cp in checkpoints if cp.event == "GRE-Prep target")
        self.assertTrue(cp_target.implicit)
        self.assertEqual(cp_target.weight, 1.5)
        self.assertIn("30_Academic Operations/GRE", cp_target.covers)
        self.assertIn("20_Concepts/Statistics/MLE.md", cp_target.covers)
        self.assertIn("20_Concepts/Statistics", cp_target.covers)

    def test_parent_pursuit_does_not_claim_child_folders(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            parent = vault / "30_Academic Operations" / "Uni"
            child = parent / "Courses" / "Stats"
            child.mkdir(parents=True)
            (parent / "PURSUIT.md").write_text(
                "---\ntype: pursuit\npursuit-id: Uni\nstatus: active\ntarget-date: 2027-02-15\n---\n")
            (child / "PURSUIT.md").write_text(
                "---\ntype: pursuit\npursuit-id: Stats\nstatus: active\ntarget-date: 2027-01-20\n---\n")
            cps, _ = load_checkpoints(vault, datetime.date(2026, 11, 3))
            by_id = {c.pursuit_id: c for c in cps}
            self.assertEqual(by_id["Uni"].covers, ())
            self.assertEqual(by_id["Stats"].covers, ("30_Academic Operations/Uni/Courses/Stats",))

    def test_load_weekly_weights(self):
        ref_date = datetime.date(2026, 11, 2)
        pursuits = find_pursuits(self.vault)
        weights, warnings = load_weekly_weights(self.vault, ref_date, pursuits)

        # 'gre' alias maps to 'GRE-Prep'
        self.assertEqual(weights.get("GRE-Prep"), 1.2)
        # 'unknown-project' warning
        self.assertTrue(any("unknown pursuit in study-weights: 'unknown-project'" in w for w in warnings))

    def test_load_tilt(self):
        ref_date = datetime.date(2026, 11, 2)
        pursuits = find_pursuits(self.vault)
        tilt, warnings = load_tilt(self.vault, ref_date, pursuits)

        # 'ecai' alias maps to 'GRE-Prep' with tilt_factor = 2.0
        self.assertEqual(tilt.get("GRE-Prep"), 2.0)
        self.assertEqual(len(warnings), 0)

        # Missing note gives empty tilt
        other_date = datetime.date(2026, 11, 3)
        tilt_other, _ = load_tilt(self.vault, other_date, pursuits)
        self.assertEqual(tilt_other, {})

    def test_effective_weight(self):
        ref_date = datetime.date(2026, 11, 2)
        agenda = load_agenda(self.vault, ref_date)

        # cp Quant Invariants has weight 3.0 (2.0 * 1.5 study_weight)
        # weekly weight for GRE-Prep is 1.2
        # tilt for GRE-Prep is 2.0
        # effective_weight = 3.0 * 1.2 * 2.0 = 7.2
        cp_qi = next(cp for cp in agenda.checkpoints if cp.event == "Quant Invariants")
        eff = effective_weight(agenda, cp_qi)
        self.assertAlmostEqual(eff, 7.2)

    def test_item_in_scope(self):
        item_exact = Item(
            card_id="1",
            kind="card",
            doc_path="20_Concepts/Statistics/MLE.md",
            deck="Theory",
            question="Q",
            state=1,
            stability=2.0,
            difficulty=5.0,
            last_review_ts=1000,
            due_ts=2000,
            concepts=(),
        )
        item_in_folder = Item(
            card_id="2",
            kind="card",
            doc_path="20_Concepts/Statistics/Subfolder/Note.md",
            deck="Theory",
            question="Q",
            state=1,
            stability=2.0,
            difficulty=5.0,
            last_review_ts=1000,
            due_ts=2000,
            concepts=(),
        )
        item_concept_link = Item(
            card_id="3",
            kind="card",
            doc_path="30_Academic Operations/Other.md",
            deck="Theory",
            question="Q",
            state=1,
            stability=2.0,
            difficulty=5.0,
            last_review_ts=1000,
            due_ts=2000,
            concepts=("20_Concepts/Statistics/MLE.md",),
        )
        item_out_of_scope = Item(
            card_id="4",
            kind="card",
            doc_path="30_Academic Operations/Unrelated.md",
            deck="Theory",
            question="Q",
            state=1,
            stability=2.0,
            difficulty=5.0,
            last_review_ts=1000,
            due_ts=2000,
            concepts=(),
        )

        covers = ["20_Concepts/Statistics/MLE.md", "20_Concepts/Statistics"]

        self.assertTrue(item_in_scope(item_exact, covers))
        self.assertTrue(item_in_scope(item_in_folder, covers))
        self.assertTrue(item_in_scope(item_concept_link, covers))
        self.assertFalse(item_in_scope(item_out_of_scope, covers))


if __name__ == "__main__":
    unittest.main()


class TestInterestsAndIntent(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.vault = Path(self._tmp.name)
        (self.vault / "20_Concepts" / "Game Design").mkdir(parents=True)
        (self.vault / "20_Concepts" / "Game Design" / "Flow Channel.md").write_text("# Flow\n")
        hubs = self.vault / "50_Personal" / "Interests"
        hubs.mkdir(parents=True)
        (hubs / "Game Design.md").write_text(
            "---\ntype: interest\nstatus: active\nstudy-weight: 0.5\naliases: [games]\n"
            "covers: [\"20_Concepts/Game Design\"]\n---\n")
        (hubs / "Philosophy.md").write_text("---\ntype: interest\nstatus: active\ncovers: []\n---\n")
        (hubs / "Chess.md").write_text(
            "---\ntype: interest\nstatus: dormant\ncovers: [\"20_Concepts/Game Design\"]\n---\n")
        (self.vault / "40_Journal").mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def test_interest_hub_becomes_a_rolling_love_checkpoint(self):
        from study.agenda import find_interests
        ref = datetime.date(2026, 11, 3)
        agenda = load_agenda(self.vault, ref)
        love = [c for c in agenda.checkpoints if c.sector == "love"]
        self.assertEqual(len(love), 1)  # empty covers and dormant hubs add nothing
        cp = love[0]
        self.assertEqual(cp.pursuit_id, "Game Design")
        self.assertEqual(cp.start, ref + datetime.timedelta(days=int(DEFAULT_PARAMS.evergreen_horizon_days)))
        self.assertEqual(cp.covers, ("20_Concepts/Game Design",))
        self.assertEqual(cp.weight, 0.5)
        keys = {k for h in find_interests(self.vault) for k in h["keys"]}
        self.assertIn("games", keys)

    def test_interest_can_be_tilted_by_alias(self):
        (self.vault / "40_Journal" / "2026-11-03.md").write_text("---\nstudy-tilt: games\n---\n")
        agenda = load_agenda(self.vault, datetime.date(2026, 11, 3))
        self.assertEqual(agenda.tilt.get("Game Design"), DEFAULT_PARAMS.tilt_factor)

    def test_daily_intent_reads_budget_and_output(self):
        from study.agenda import load_daily_intent
        ref = datetime.date(2026, 11, 3)
        self.assertEqual(load_daily_intent(self.vault, ref), {"budget": None, "output": None})
        (self.vault / "40_Journal" / "2026-11-03.md").write_text(
            "---\nstudy-budget: 25\nstudy-output: \"2 PAC Ex4 problems solved\"\n---\n")
        self.assertEqual(load_daily_intent(self.vault, ref),
                         {"budget": 25.0, "output": "2 PAC Ex4 problems solved"})
        (self.vault / "40_Journal" / "2026-11-03.md").write_text("---\nstudy-budget: lots\n---\n")
        self.assertIsNone(load_daily_intent(self.vault, ref)["budget"])
