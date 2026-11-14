"""tests/test_study_value.py —— Unit tests for study.value."""

import datetime
import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from srs.fsrs import FSRS, State
from study.params import DEFAULT_PARAMS, StudyParams
from study.types import Agenda, Checkpoint, EVERGREEN_LABEL, Item
from study.value import (
    date_to_ts,
    expected_recall_after_review,
    is_new,
    readiness,
    recall_at,
    score_item,
    score_items,
    to_fsrs_card,
)


class TestStudyValue(unittest.TestCase):
    def setUp(self):
        self.fsrs = FSRS()
        self.ref_date = datetime.date(2026, 11, 2)
        # 2026-11-02 12:00:00 UTC
        self.now_ts = int(
            datetime.datetime(2026, 11, 2, 12, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
        )

        self.cp1 = Checkpoint(
            pursuit_id="GRE",
            pursuit_path="30_Academic Operations/GRE/PURSUIT.md",
            event="GRE Exam",
            start=datetime.date(2026, 11, 12),
            end=None,
            covers=("20_Concepts/Statistics/MLE.md",),
            weight=1.0,
        )
        self.cp2 = Checkpoint(
            pursuit_id="ECAI",
            pursuit_path="30_Academic Operations/ECAI/PURSUIT.md",
            event="ECAI Milestone",
            start=datetime.date(2026, 11, 20),
            end=None,
            covers=("20_Concepts/Statistics/MLE.md",),
            weight=1.0,
        )
        self.cp_passed = Checkpoint(
            pursuit_id="Past",
            pursuit_path="30_Academic Operations/Past/PURSUIT.md",
            event="Past Event",
            start=datetime.date(2026, 10, 1),
            end=None,
            covers=("20_Concepts/Statistics/MLE.md",),
            weight=1.0,
        )

    def test_date_to_ts(self):
        d = datetime.date(2026, 11, 2)
        ts = date_to_ts(d, DEFAULT_PARAMS)
        dt = datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc)
        self.assertEqual(dt.year, 2026)
        self.assertEqual(dt.month, 11)
        self.assertEqual(dt.day, 2)
        self.assertEqual(dt.hour, DEFAULT_PARAMS.horizon_hour_utc)
        self.assertEqual(dt.minute, 0)
        self.assertEqual(dt.second, 0)

    def test_new_item_gain_positive(self):
        item = Item(
            card_id="c_new",
            kind="card",
            doc_path="20_Concepts/Statistics/MLE.md",
            deck="Theory",
            question="Q",
            state=0,
            stability=0.0,
            difficulty=5.0,
            last_review_ts=None,
            due_ts=self.now_ts,
        )
        self.assertTrue(is_new(item))
        agenda = Agenda(ref_date=self.ref_date, checkpoints=(self.cp1,))
        scored = score_item(item, agenda, self.now_ts, DEFAULT_PARAMS, self.fsrs)

        self.assertGreater(scored.score, 0.0)
        for term in scored.terms:
            self.assertEqual(term.recall_without, 0.0)
            self.assertGreater(term.recall_with, 0.0)
            self.assertGreater(term.gain, 0.0)
            self.assertGreater(term.contribution, 0.0)

    def test_stability_comparison(self):
        # An item with stability 2 vs stability 200 reviewed 5 days ago
        last_rev = self.now_ts - 5 * 86400
        item_unstable = Item(
            card_id="c_unstable",
            kind="card",
            doc_path="20_Concepts/Statistics/MLE.md",
            deck="Theory",
            question="Q",
            state=2,
            stability=2.0,
            difficulty=5.0,
            last_review_ts=last_rev,
            due_ts=self.now_ts,
        )
        item_stable = Item(
            card_id="c_stable",
            kind="card",
            doc_path="20_Concepts/Statistics/MLE.md",
            deck="Theory",
            question="Q",
            state=2,
            stability=200.0,
            difficulty=5.0,
            last_review_ts=last_rev,
            due_ts=self.now_ts,
        )
        agenda = Agenda(ref_date=self.ref_date, checkpoints=(self.cp1,))
        scored_unstable = score_item(item_unstable, agenda, self.now_ts, DEFAULT_PARAMS, self.fsrs)
        scored_stable = score_item(item_stable, agenda, self.now_ts, DEFAULT_PARAMS, self.fsrs)

        # Unstable item gains much more from review than already very stable item
        self.assertGreater(scored_unstable.score, scored_stable.score)

    def test_item_in_two_checkpoints_outscores_one(self):
        item = Item(
            card_id="c1",
            kind="card",
            doc_path="20_Concepts/Statistics/MLE.md",
            deck="Theory",
            question="Q",
            state=2,
            stability=5.0,
            difficulty=5.0,
            last_review_ts=self.now_ts - 3 * 86400,
            due_ts=self.now_ts,
        )
        agenda_one = Agenda(ref_date=self.ref_date, checkpoints=(self.cp1,))
        agenda_two = Agenda(ref_date=self.ref_date, checkpoints=(self.cp1, self.cp2))

        scored_one = score_item(item, agenda_one, self.now_ts, DEFAULT_PARAMS, self.fsrs)
        scored_two = score_item(item, agenda_two, self.now_ts, DEFAULT_PARAMS, self.fsrs)

        self.assertGreater(scored_two.score, scored_one.score)
        self.assertEqual(len(scored_one.terms), 2)  # cp1 + evergreen
        self.assertEqual(len(scored_two.terms), 3)  # cp1 + cp2 + evergreen

    def test_tilt_doubles_checkpoint_contribution(self):
        item = Item(
            card_id="c1",
            kind="card",
            doc_path="20_Concepts/Statistics/MLE.md",
            deck="Theory",
            question="Q",
            state=2,
            stability=5.0,
            difficulty=5.0,
            last_review_ts=self.now_ts - 3 * 86400,
            due_ts=self.now_ts,
        )
        agenda_normal = Agenda(ref_date=self.ref_date, checkpoints=(self.cp1,))
        agenda_tilted = Agenda(
            ref_date=self.ref_date,
            checkpoints=(self.cp1,),
            tilt={"GRE": 2.0},
        )

        scored_normal = score_item(item, agenda_normal, self.now_ts, DEFAULT_PARAMS, self.fsrs)
        scored_tilted = score_item(item, agenda_tilted, self.now_ts, DEFAULT_PARAMS, self.fsrs)

        term_normal = next(t for t in scored_normal.terms if t.label == "GRE Exam")
        term_tilted = next(t for t in scored_tilted.terms if t.label == "GRE Exam")

        self.assertAlmostEqual(term_tilted.contribution, 2.0 * term_normal.contribution)
        # Evergreen term contribution should be unchanged
        eg_normal = next(t for t in scored_normal.terms if t.label == EVERGREEN_LABEL)
        eg_tilted = next(t for t in scored_tilted.terms if t.label == EVERGREEN_LABEL)
        self.assertAlmostEqual(eg_tilted.contribution, eg_normal.contribution)

    def test_passed_checkpoint_omitted_evergreen_present(self):
        item = Item(
            card_id="c1",
            kind="card",
            doc_path="20_Concepts/Statistics/MLE.md",
            deck="Theory",
            question="Q",
            state=2,
            stability=5.0,
            difficulty=5.0,
            last_review_ts=self.now_ts - 3 * 86400,
            due_ts=self.now_ts,
        )
        agenda = Agenda(ref_date=self.ref_date, checkpoints=(self.cp_passed,))
        scored = score_item(item, agenda, self.now_ts, DEFAULT_PARAMS, self.fsrs)

        # cp_passed should not contribute any term
        labels = [t.label for t in scored.terms]
        self.assertNotIn("Past Event", labels)
        self.assertIn(EVERGREEN_LABEL, labels)
        self.assertEqual(len(scored.terms), 1)

    def test_score_items_excludes_suspended_and_is_deterministic(self):
        item_normal = Item(
            card_id="c_normal",
            kind="card",
            doc_path="20_Concepts/Statistics/MLE.md",
            deck="Theory",
            question="Q",
            state=2,
            stability=5.0,
            difficulty=5.0,
            last_review_ts=self.now_ts - 3 * 86400,
            due_ts=self.now_ts,
        )
        item_suspended = Item(
            card_id="c_suspended",
            kind="card",
            doc_path="20_Concepts/Statistics/MLE.md",
            deck="Theory",
            question="Q",
            state=-1,
            stability=5.0,
            difficulty=5.0,
            last_review_ts=self.now_ts - 3 * 86400,
            due_ts=self.now_ts,
        )
        agenda = Agenda(ref_date=self.ref_date, checkpoints=(self.cp1,))
        scored_list_1 = score_items([item_normal, item_suspended], agenda, self.now_ts, DEFAULT_PARAMS, self.fsrs)
        scored_list_2 = score_items([item_suspended, item_normal], agenda, self.now_ts, DEFAULT_PARAMS, self.fsrs)

        self.assertEqual(len(scored_list_1), 1)
        self.assertEqual(scored_list_1[0].item.card_id, "c_normal")
        self.assertEqual(scored_list_1, scored_list_2)

    def test_readiness_non_increasing(self):
        item = Item(
            card_id="c1",
            kind="card",
            doc_path="20_Concepts/Statistics/MLE.md",
            deck="Theory",
            question="Q",
            state=2,
            stability=10.0,
            difficulty=5.0,
            last_review_ts=self.now_ts,
            due_ts=self.now_ts,
        )
        dates = [
            datetime.date(2026, 11, 2),
            datetime.date(2026, 11, 10),
            datetime.date(2026, 11, 20),
        ]
        r = readiness([item], ["20_Concepts/Statistics/MLE.md"], dates, DEFAULT_PARAMS, self.fsrs)
        self.assertEqual(len(r), 3)
        self.assertGreaterEqual(r[0]["mean_recall"], r[1]["mean_recall"])
        self.assertGreaterEqual(r[1]["mean_recall"], r[2]["mean_recall"])

    def test_readiness_empty_scope(self):
        dates = [datetime.date(2026, 11, 2)]
        r = readiness([], ["20_Concepts/Statistics"], dates, DEFAULT_PARAMS, self.fsrs)
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["mean_recall"], 0.0)
        self.assertEqual(r[0]["items"], 0)

    def test_expected_recall_after_review_bounds(self):
        for state in [0, 1, 2]:
            for stab in [0.1, 1.0, 5.0, 50.0]:
                item = Item(
                    card_id=f"c_{state}_{stab}",
                    kind="card",
                    doc_path="20_Concepts/Statistics/MLE.md",
                    deck="Theory",
                    question="Q",
                    state=state,
                    stability=stab,
                    difficulty=5.0,
                    last_review_ts=self.now_ts if state != 0 else None,
                    due_ts=self.now_ts,
                )
                for h_days in [0, 1, 10, 30, 100]:
                    h_ts = self.now_ts + h_days * 86400
                    exp_r = expected_recall_after_review(
                        item, self.now_ts, h_ts, DEFAULT_PARAMS, self.fsrs
                    )
                    self.assertGreaterEqual(exp_r, 0.0)
                    self.assertLessEqual(exp_r, 1.0)


if __name__ == "__main__":
    unittest.main()
