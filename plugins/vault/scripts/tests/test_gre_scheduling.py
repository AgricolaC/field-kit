#!/usr/bin/env python3
"""Exam horizon interval clamping (PRD 5.4, AC#7)."""

import datetime
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gre.scheduling import EXAM_DATE, clamp_interval, days_to_exam, next_review_date


class TestHorizonClamp(unittest.TestCase):

    def test_no_review_is_ever_scheduled_past_the_exam(self):
        # AC#7, swept over every study day remaining and a wide stability range.
        today = datetime.date(2026, 1, 1)
        checked = 0
        while today < EXAM_DATE:
            for stability in (0.5, 3.0, 21.0, 365.0, 10000.0):
                due = next_review_date(stability, today)
                self.assertLessEqual(due, EXAM_DATE)
                self.assertGreater(due, today)
                checked += 1
            today += datetime.timedelta(days=1)
        self.assertGreater(checked, 1000)

    def test_exam_day_and_post_exam_clamp_deactivates_to_standard_fsrs(self):
        # When test day arrives or passes, the horizon clamp deactivates and
        # standard FSRS intervals are preserved rather than collapsing to daily.
        for offset in (0, 1, 5, 30):
            d = EXAM_DATE + datetime.timedelta(days=offset)
            self.assertEqual(clamp_interval(90, d), 90)
            self.assertEqual(clamp_interval(5, d), 5)
            self.assertGreater(next_review_date(500.0, d), d + datetime.timedelta(days=30))

    def test_datetime_instances_preserve_type_and_timezone(self):
        tz = datetime.timezone.utc
        now = datetime.datetime(2026, 9, 17, 14, 30, 0, tzinfo=tz)
        self.assertEqual(days_to_exam(now), 44)
        self.assertEqual(clamp_interval(90, now), 22)
        due = next_review_date(5.0, now)
        self.assertIsInstance(due, datetime.datetime)
        self.assertEqual(due.tzinfo, tz)
        self.assertEqual(due.hour, 14)
        self.assertEqual(due.minute, 30)

    def test_invalid_types_and_stability_raise(self):
        from gre.scheduling import _to_date
        with self.assertRaises(TypeError):
            _to_date("2026-10-31")
        with self.assertRaises(ValueError):
            next_review_date(0.0, datetime.date(2026, 9, 17))
        with self.assertRaises(ValueError):
            next_review_date(-1.0, datetime.date(2026, 9, 17))
        with self.assertRaises(ValueError):
            next_review_date(float("nan"), datetime.date(2026, 9, 17))
        with self.assertRaises(ValueError):
            next_review_date(float("inf"), datetime.date(2026, 9, 17))

    def test_clamp_is_half_the_remaining_horizon(self):
        today = datetime.date(2026, 9, 17)   # 44 days out
        self.assertEqual(days_to_exam(today), 44)
        self.assertEqual(clamp_interval(90, today), 22)

    def test_short_intervals_pass_through_unclamped(self):
        today = datetime.date(2026, 9, 17)
        self.assertEqual(clamp_interval(5, today), 5)

    def test_interval_never_drops_below_one_day(self):
        for offset in (0, 1, 2):
            today = EXAM_DATE - datetime.timedelta(days=offset)
            self.assertGreaterEqual(clamp_interval(30, today), 1)

    def test_past_the_exam_still_returns_a_usable_interval(self):
        after = EXAM_DATE + datetime.timedelta(days=10)
        self.assertGreaterEqual(clamp_interval(30, after), 1)


if __name__ == "__main__":
    unittest.main()
