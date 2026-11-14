#!/usr/bin/env python3
"""End-to-end section scoring through the public facade."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gre_engine import score_section


class TestScoreSection(unittest.TestCase):

    def test_perfect_paper_scores_170(self):
        result = score_section(s1_raw=12, s2_raw=15)
        self.assertEqual(result.route, "hard")
        self.assertEqual(result.total_raw, 27)
        self.assertEqual(result.scaled_score, 170)

    def test_one_miss_strictly_drops_the_score(self):
        # PURSUIT.md section 2: any single omission costs the 170.
        self.assertEqual(score_section(12, 14).scaled_score, 169)
        self.assertEqual(score_section(11, 15).scaled_score, 169)

    def test_routing_is_taken_from_section_1(self):
        self.assertEqual(score_section(4, 15).route, "easy")
        self.assertEqual(score_section(5, 15).route, "medium")
        self.assertEqual(score_section(9, 15).route, "hard")

    def test_standard_error_is_reported(self):
        result = score_section(9, 8)
        self.assertGreater(result.standard_error, 0.0)
        self.assertLess(result.standard_error, 9.0)

    def test_section_2_raw_is_range_checked(self):
        with self.assertRaises(ValueError):
            score_section(12, 16)
        with self.assertRaises(ValueError):
            score_section(12, -1)

    def test_equal_raw_rewards_the_harder_route(self):
        # Total 19 reachable on all three routes.
        easy = score_section(4, 15).scaled_score
        medium = score_section(5, 14).scaled_score
        hard = score_section(9, 10).scaled_score
        self.assertLess(easy, medium)
        self.assertLess(medium, hard)

    def test_non_integer_raw_scores_raise_type_error(self):
        with self.assertRaises(TypeError):
            score_section(5.5, 10)
        with self.assertRaises(TypeError):
            score_section(5, 10.5)
        with self.assertRaises(TypeError):
            score_section("5", 10)


if __name__ == "__main__":
    unittest.main()
