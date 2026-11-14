#!/usr/bin/env python3
"""Total deterministic rating mapper (PRD 5.5, AC#3)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gre.rating import derive_rating, pacing_flag


class TestTotality(unittest.TestCase):

    def test_every_tuple_yields_a_valid_rating(self):
        # AC#3: zero undefined intervals, zero exceptions.
        for domain in ("quant", "verbal"):
            for result in (0, 1):
                for tier in range(5):
                    for decisec in range(0, 3001):
                        rating = derive_rating(result, tier, decisec / 10.0, domain)
                        self.assertIn(rating, (1, 2, 3, 4))

    def test_boundaries_are_closed_on_the_documented_side(self):
        # Quant: [40, 80] is GOOD, (80, 120] is HARD, < 40 is EASY.
        self.assertEqual(derive_rating(1, 0, 39.9, "quant"), 4)
        self.assertEqual(derive_rating(1, 0, 40.0, "quant"), 3)
        self.assertEqual(derive_rating(1, 0, 80.0, "quant"), 3)
        self.assertEqual(derive_rating(1, 0, 80.1, "quant"), 2)
        self.assertEqual(derive_rating(1, 0, 120.0, "quant"), 2)
        self.assertEqual(derive_rating(1, 0, 120.1, "quant"), 1)

    def test_verbal_boundaries(self):
        self.assertEqual(derive_rating(1, 0, 24.9, "verbal"), 4)
        self.assertEqual(derive_rating(1, 0, 25.0, "verbal"), 3)
        self.assertEqual(derive_rating(1, 0, 60.0, "verbal"), 3)
        self.assertEqual(derive_rating(1, 0, 60.1, "verbal"), 2)
        self.assertEqual(derive_rating(1, 0, 90.0, "verbal"), 2)
        self.assertEqual(derive_rating(1, 0, 90.1, "verbal"), 1)


class TestScaffoldDominance(unittest.TestCase):

    def test_incorrect_is_always_again(self):
        for tier in range(5):
            for latency in (0.0, 30.0, 300.0):
                self.assertEqual(derive_rating(0, tier, latency, "quant"), 1)

    def test_tier_two_and_above_is_always_again(self):
        # Anti-atrophy: heavy scaffolding never earns retention credit.
        for tier in (2, 3, 4):
            self.assertEqual(derive_rating(1, tier, 5.0, "quant"), 1)

    def test_tier_one_caps_at_hard(self):
        for latency in (5.0, 60.0, 119.0):
            self.assertEqual(derive_rating(1, 1, latency, "quant"), 2)

    def test_tier_one_still_times_out(self):
        self.assertEqual(derive_rating(1, 1, 121.0, "quant"), 1)


class TestRejections(unittest.TestCase):

    def test_bad_inputs_raise(self):
        with self.assertRaises(ValueError):
            derive_rating(2, 0, 10.0, "quant")
        with self.assertRaises(ValueError):
            derive_rating(1, 5, 10.0, "quant")
        with self.assertRaises(ValueError):
            derive_rating(1, 1.5, 10.0, "quant")
        with self.assertRaises(ValueError):
            derive_rating(1, 0, -1.0, "quant")
        with self.assertRaises(ValueError):
            derive_rating(1, 0, float("nan"), "quant")
        with self.assertRaises(ValueError):
            derive_rating(1, 0, float("inf"), "quant")
        with self.assertRaises(ValueError):
            pacing_flag(float("nan"), "quant")
        with self.assertRaises(ValueError):
            pacing_flag(float("inf"), "quant")
        with self.assertRaises(ValueError):
            derive_rating(True, 0, 10.0, "quant")
        with self.assertRaises(ValueError):
            derive_rating(1, True, 10.0, "quant")
        with self.assertRaises(ValueError):
            derive_rating(1, 1.0, 10.0, "quant")
        with self.assertRaises(ValueError):
            derive_rating(1, 0, 10.0, "awa")


class TestPacingFlag(unittest.TestCase):

    def test_flags_partition_the_line(self):
        self.assertEqual(pacing_flag(10.0, "quant"), "fast")
        self.assertEqual(pacing_flag(60.0, "quant"), "on_pace")
        self.assertEqual(pacing_flag(100.0, "quant"), "slow")
        self.assertEqual(pacing_flag(121.0, "quant"), "timeout")

    def test_abort_overrides(self):
        self.assertEqual(pacing_flag(10.0, "quant", aborted=True), "aborted")


if __name__ == "__main__":
    unittest.main()
