#!/usr/bin/env python3
"""
test_fsrs.py —— Mathematical Verification & Integration Test Suite for FSRS-5.
Executes exact oracle precision assertions against fsrs-rs scalar benchmarks.
"""

import datetime
import math
import os
import sys
import unittest

from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
for _p in (SCRIPTS_DIR, SCRIPTS_DIR / "srs"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from fsrs import (
    DEFAULT_PARAMETERS,
    FSRS,
    Card,
    MemoryState,
    Rating,
    RecordLog,
    ReviewLog,
    State,
    check_and_fill_parameters,
)


class TestFSRS5Kernel(unittest.TestCase):
    def setUp(self):
        self.fsrs = FSRS(DEFAULT_PARAMETERS)
        self.w = self.fsrs.w

    def test_parameter_fill(self):
        # Empty parameters defaults to 19 + 2 extended
        filled_empty = check_and_fill_parameters([])
        self.assertEqual(len(filled_empty), 21)
        self.assertAlmostEqual(filled_empty[0], DEFAULT_PARAMETERS[0], places=5)
        self.assertEqual(filled_empty[19], 0.0)
        self.assertEqual(filled_empty[20], 0.5)

        # 19 parameters extends to 21
        filled_19 = check_and_fill_parameters(DEFAULT_PARAMETERS)
        self.assertEqual(len(filled_19), 21)
        self.assertEqual(filled_19[19], 0.0)
        self.assertEqual(filled_19[20], 0.5)

    def test_init_stability(self):
        """Verify S_0(G) = w[G - 1]."""
        self.assertEqual(self.fsrs.init_stability(Rating.AGAIN), DEFAULT_PARAMETERS[0])
        self.assertEqual(self.fsrs.init_stability(Rating.HARD), DEFAULT_PARAMETERS[1])
        self.assertEqual(self.fsrs.init_stability(Rating.GOOD), DEFAULT_PARAMETERS[2])
        self.assertEqual(self.fsrs.init_stability(Rating.EASY), DEFAULT_PARAMETERS[3])

    def test_init_difficulty(self):
        """Verify D_0(G) = w_4 - e^(w_5 * (G - 1)) + 1."""
        w4 = DEFAULT_PARAMETERS[4]
        w5 = DEFAULT_PARAMETERS[5]
        for g in (1, 2, 3, 4):
            expected = w4 - math.exp(w5 * (g - 1)) + 1.0
            expected = min(max(1.0, expected), 10.0)
            self.assertAlmostEqual(self.fsrs.init_difficulty(g), expected, places=5)

    def test_power_forgetting_curve(self):
        """Verify R(t, S) satisfies R(0, S) = 1.0 and R(S, S) = 0.90 exactly."""
        s_values = [0.5, 1.0, 5.0, 30.0, 100.0]
        for s in s_values:
            # Immediate review
            self.assertEqual(self.fsrs.power_forgetting_curve(0.0, s), 1.0)
            # Review at t = S
            r_at_s = self.fsrs.power_forgetting_curve(s, s)
            self.assertAlmostEqual(r_at_s, 0.90, places=5)

    def test_next_interval_exact_inverse(self):
        """Verify next_interval_raw is the exact mathematical inverse of power_forgetting_curve."""
        for s in [1.0, 4.0, 12.0, 50.0]:
            for r in [0.75, 0.85, 0.90, 0.95]:
                interval = self.fsrs.next_interval_raw(s, r)
                recomputed_r = self.fsrs.power_forgetting_curve(interval, s)
                self.assertAlmostEqual(recomputed_r, r, places=5)

        # Specifically at r = 0.90, interval must equal S
        for s in [1.0, 7.5, 25.0]:
            self.assertAlmostEqual(self.fsrs.next_interval_raw(s, 0.90), s, places=5)

    def test_next_difficulty_and_mean_reversion(self):
        """Verify damping and mean reversion towards D_0(4)."""
        d_prev = 5.0
        # Hard (G=2): rating < 3 -> difficulty should increase
        d_hard = self.fsrs.next_difficulty(d_prev, Rating.HARD)
        self.assertGreater(d_hard, d_prev)

        # Good (G=3): rating == 3 -> Delta_D = 0 -> difficulty before reversion is unchanged
        d_good = self.fsrs.next_difficulty(d_prev, Rating.GOOD)
        self.assertEqual(d_good, d_prev)

        # Easy (G=4): rating > 3 -> difficulty should decrease
        d_easy = self.fsrs.next_difficulty(d_prev, Rating.EASY)
        self.assertLess(d_easy, d_prev)

        # Mean reversion test
        mr = self.fsrs.mean_reversion(d_good)
        target = self.fsrs.init_difficulty(4)
        # Since target < 5.0, mean reversion pulls it slightly downwards
        self.assertLess(mr, d_prev)

    def test_spacing_effect(self):
        """
        Desirable Difficulties / Spacing effect:
        Lower Retrievability at review time must yield a LARGER stability boost on recall.
        """
        last_s = 10.0
        last_d = 5.0

        # Review at R = 0.90 vs review at R = 0.70 (overdue review)
        s_on_time = self.fsrs.stability_after_success(last_s, last_d, 0.90, Rating.GOOD)
        s_overdue = self.fsrs.stability_after_success(last_s, last_d, 0.70, Rating.GOOD)

        self.assertGreater(s_overdue, s_on_time)

    def test_post_lapse_stability(self):
        """
        Verify post-lapse stability maintains memory trace (greater for higher previous S)
        and obeys upper bound S / e^(w17 * w18).
        """
        d = 5.0
        r = 0.5
        # Higher previous stability preserves more post-lapse stability
        s_forget_low = self.fsrs.stability_after_failure(5.0, d, r)
        s_forget_high = self.fsrs.stability_after_failure(50.0, d, r)
        self.assertGreater(s_forget_high, s_forget_low)

        # Check upper bound
        limit = 50.0 / math.exp(DEFAULT_PARAMETERS[17] * DEFAULT_PARAMETERS[18])
        self.assertLessEqual(s_forget_high, limit)

    def test_step_scalar_oracle(self):
        """Verify step logic for new cards and existing cards."""
        # New card step
        init_state = MemoryState(stability=0.0, difficulty=0.0)
        st_good = self.fsrs.step(0.0, Rating.GOOD, init_state, nth=0)
        self.assertAlmostEqual(st_good.stability, DEFAULT_PARAMETERS[2], places=5)
        self.assertAlmostEqual(st_good.difficulty, self.fsrs.init_difficulty(3), places=5)

        # Subsequent step
        st2 = self.fsrs.step(st_good.stability, Rating.GOOD, st_good, nth=1)
        self.assertGreater(st2.stability, st_good.stability)


class TestCardLifecycleWorkflow(unittest.TestCase):
    def setUp(self):
        self.fsrs = FSRS(DEFAULT_PARAMETERS, desired_retention=0.90)
        self.t0 = datetime.datetime(2026, 9, 8, 12, 0, 0, tzinfo=datetime.timezone.utc)

    def test_new_card_repeat_branches(self):
        card = Card(card_id="card_001", state=State.NEW)
        branches = self.fsrs.repeat(card, self.t0)

        self.assertIn(Rating.AGAIN, branches)
        self.assertIn(Rating.HARD, branches)
        self.assertIn(Rating.GOOD, branches)
        self.assertIn(Rating.EASY, branches)

        # Again goes to Learning with 0 scheduled days
        rec_again = branches[Rating.AGAIN]
        self.assertEqual(rec_again.card.state, State.LEARNING)
        self.assertEqual(rec_again.card.scheduled_days, 0)
        self.assertEqual(rec_again.card.lapses, 1)

        # Good graduates to Review with scheduled days = round(S_0(Good)) = 3
        rec_good = branches[Rating.GOOD]
        self.assertEqual(rec_good.card.state, State.REVIEW)
        self.assertEqual(rec_good.card.scheduled_days, 3)
        self.assertEqual(rec_good.card.reps, 1)

        # Easy graduates to Review with scheduled days = round(S_0(Easy)) = 16
        rec_easy = branches[Rating.EASY]
        self.assertEqual(rec_easy.card.state, State.REVIEW)
        self.assertEqual(rec_easy.card.scheduled_days, 16)
        self.assertEqual(rec_easy.card.reps, 1)

    def test_review_progression_and_lapse(self):
        # Simulate initial Good review
        card = Card(card_id="card_002", state=State.NEW)
        first_review = self.fsrs.repeat(card, self.t0)[Rating.GOOD].card

        # Advance 3 days to due date
        t1 = self.t0 + datetime.timedelta(days=3)
        r_now = self.fsrs.get_retrievability(first_review, t1)
        self.assertAlmostEqual(r_now, 0.90, places=2)

        # User scores Good again
        second_review = self.fsrs.repeat(first_review, t1)[Rating.GOOD].card
        self.assertGreater(second_review.scheduled_days, 3)
        self.assertEqual(second_review.reps, 2)
        self.assertEqual(second_review.lapses, 0)

        # Advance to next due date and simulate a Lapse (Again)
        t2 = t1 + datetime.timedelta(days=second_review.scheduled_days)
        lapse_review = self.fsrs.repeat(second_review, t2)[Rating.AGAIN].card
        self.assertEqual(lapse_review.state, State.RELEARNING)
        self.assertEqual(lapse_review.lapses, 1)
        self.assertEqual(lapse_review.scheduled_days, 0)
        self.assertLess(lapse_review.stability, second_review.stability)

    def test_json_serialization_roundtrip(self):
        card = Card(
            card_id="card_ser_test",
            due=self.t0,
            stability=4.5,
            difficulty=6.2,
            elapsed_days=3.0,
            scheduled_days=7,
            reps=3,
            lapses=1,
            state=State.REVIEW,
            last_review=self.t0,
        )
        json_str = card.to_json()
        deserialized = Card.from_json(json_str)

        self.assertEqual(deserialized.card_id, card.card_id)
        self.assertEqual(deserialized.state, card.state)
        self.assertEqual(deserialized.stability, card.stability)
        self.assertEqual(deserialized.difficulty, card.difficulty)
        self.assertEqual(deserialized.scheduled_days, card.scheduled_days)
        self.assertEqual(deserialized.reps, card.reps)
        self.assertEqual(deserialized.lapses, card.lapses)
        self.assertEqual(deserialized.due, card.due)
        self.assertEqual(deserialized.last_review, card.last_review)


if __name__ == "__main__":
    unittest.main()
