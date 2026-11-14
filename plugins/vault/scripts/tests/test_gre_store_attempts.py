#!/usr/bin/env python3
"""Tests for GRE Telemetry Store attempt logging, automated rating, and FSRS horizon coupling."""

import datetime
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gre.store import GRETelemetryStore, AttemptRecord
from gre.scheduling import EXAM_DATE


class TestGREStoreAttempts(unittest.TestCase):

    def setUp(self):
        self.store = GRETelemetryStore(":memory:")
        self.store.init_db()
        self.store.create_archetype("quant:mc:percentages", "quant", "MC", "Percentages")
        self.store.create_item(
            id="item_pct_1",
            archetype_id="quant:mc:percentages",
            provenance="ets_published",
            source="gre-math-review.pdf:p20",
            question_type="MC_SINGLE",
            question_data={"stem": "What is 20% of 80?", "choices": ["16", "18"], "answer": "16"},
            b_difficulty=150.0,
            fsrs_stability=0.0,
            fsrs_difficulty=5.0,
            due_timestamp=1000
        )

    def tearDown(self):
        self.store.close()

    def test_record_attempt_derives_rating_and_pacing(self):
        # Quant: 30s latency, unassisted (tier 0), correct -> EASY (4), fast
        record = self.store.record_attempt(
            item_id="item_pct_1",
            latency_seconds=30.0,
            result=1,
            scaffold_tier=0,
            context="drill",
            timestamp=1700000000
        )
        self.assertIsInstance(record, AttemptRecord)
        self.assertEqual(record.item_id, "item_pct_1")
        self.assertEqual(record.derived_rating, 4)
        self.assertEqual(record.pacing_flag, "fast")
        self.assertEqual(record.result, 1)

        # Quant: 100s latency, unassisted, correct -> HARD (2), slow
        record2 = self.store.record_attempt(
            item_id="item_pct_1",
            latency_seconds=100.0,
            result=1,
            scaffold_tier=0,
            context="drill",
            timestamp=1700000100
        )
        self.assertEqual(record2.derived_rating, 2)
        self.assertEqual(record2.pacing_flag, "slow")

    def test_item_fsrs_coordinates_advance(self):
        # Fresh item has reps=0, seen_count=0
        item_before = self.store.get_item("item_pct_1")
        self.assertEqual(item_before["reps"], 0)
        self.assertEqual(item_before["seen_count"], 0)
        self.assertEqual(item_before["lapses"], 0)

        # Log an easy review
        ts = 1700000000
        self.store.record_attempt("item_pct_1", latency_seconds=35.0, result=1, scaffold_tier=0, timestamp=ts)

        item_after = self.store.get_item("item_pct_1")
        self.assertEqual(item_after["seen_count"], 1)
        self.assertEqual(item_after["reps"], 1)
        self.assertEqual(item_after["lapses"], 0)
        self.assertGreater(item_after["fsrs_stability"], 0.0)
        self.assertEqual(item_after["last_review_timestamp"], ts)
        self.assertGreater(item_after["due_timestamp"], ts)

    def test_lapse_increments_lapses(self):
        # Result=0 is a lapse -> AGAIN (1)
        self.store.record_attempt("item_pct_1", latency_seconds=50.0, result=0, scaffold_tier=0, timestamp=1700000000)

        item = self.store.get_item("item_pct_1")
        self.assertEqual(item["lapses"], 1)
        self.assertEqual(item["seen_count"], 1)

    def test_exam_horizon_clamp_enforced_on_due_timestamp(self):
        # Date near exam: 2026-10-25
        near_exam_dt = datetime.datetime(2026, 10, 25, 12, 0, 0, tzinfo=datetime.timezone.utc)
        ts = int(near_exam_dt.timestamp())

        # Perform review
        self.store.record_attempt("item_pct_1", latency_seconds=30.0, result=1, scaffold_tier=0, timestamp=ts)
        item = self.store.get_item("item_pct_1")

        due_dt = datetime.datetime.fromtimestamp(item["due_timestamp"], tz=datetime.timezone.utc)
        # AC#7: Due date must NEVER exceed EXAM_DATE (2026-10-31)
        self.assertLessEqual(due_dt.date(), EXAM_DATE)

    def test_get_attempts_for_item(self):
        self.store.record_attempt("item_pct_1", latency_seconds=40.0, result=1, scaffold_tier=0, timestamp=1000)
        self.store.record_attempt("item_pct_1", latency_seconds=50.0, result=1, scaffold_tier=0, timestamp=2000)

        attempts = self.store.get_attempts_for_item("item_pct_1")
        self.assertEqual(len(attempts), 2)
        self.assertEqual(attempts[0]["timestamp"], 1000)
        self.assertEqual(attempts[1]["timestamp"], 2000)


if __name__ == "__main__":
    unittest.main()
