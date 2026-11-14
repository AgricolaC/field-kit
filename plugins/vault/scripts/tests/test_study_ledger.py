#!/usr/bin/env python3
"""
test_study_ledger.py —— Mode ledger accounting (ADR-0028), including the
regressions found in the 2026-11-03 independent review.
"""

import datetime
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from study import ledger  # noqa: E402
from study.params import DEFAULT_PARAMS  # noqa: E402

DAY = datetime.date(2026, 11, 5)  # a Thursday -> campus by default


def write(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8")


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.v = Path(self._tmp.name)
        write(self.v, "00_Life_Atlas.md", """
            ---
            type: atlas
            commitments:
              - {days: thu, at: "12:00", minutes: 120, what: "Joint study", counts: {deep: ECAI}}
              - {days: [thu], at: "16:00", minutes: 60, what: "Shopping with partner", counts: [maintenance, {deep: X}]}
              - {days: [thu], at: "19:30", minutes: 180, what: "Partner", counts: {presence: null}, soft: true, frees: build}
            ---
            """)

    def tearDown(self):
        self._tmp.cleanup()

    def cap(self):
        return ledger.planned_capacity(self.v, DAY, DEFAULT_PARAMS)

    def test_string_days_and_split_counts(self):
        c = self.cap()["containers"]
        base = DEFAULT_PARAMS.day_kind_defaults["campus"]
        self.assertEqual(c["deep"], base["deep"] + 120 + 30)       # joint study + half of shopping
        self.assertEqual(c["maintenance"], base["maintenance"] + 30)  # the other half, not the full 60
        self.assertEqual(self.cap()["fixed_minutes"], 120 + 60 + 180)

    def test_daily_override_replaces_the_total_instead_of_adding_commitments(self):
        write(self.v, f"40_Journal/{DAY.isoformat()}.md", "---\ncapacity: {deep: 200}\n---\n")
        self.assertEqual(self.cap()["containers"]["deep"], 200)

    def test_skipped_soft_commitment_frees_its_time(self):
        before = self.cap()["containers"]["build"]
        write(self.v, f"40_Journal/{DAY.isoformat()}.md", "---\nskip: [Partner]\n---\n")
        after = self.cap()
        self.assertEqual(after["containers"]["build"], before + 180)
        self.assertEqual(after["fixed_minutes"], 120 + 60)

    def test_zero_study_budget_is_respected(self):
        write(self.v, f"40_Journal/{DAY.isoformat()}.md", "---\nstudy-budget: 0\n---\n")
        self.assertEqual(self.cap()["containers"]["retrieval"], 0)

    def test_calibration_needs_enough_days_and_is_clamped(self):
        for i in range(1, 4):
            d = DAY - datetime.timedelta(days=i)
            planned = ledger.planned_capacity(self.v, d, DEFAULT_PARAMS)["containers"]["deep"]
            write(self.v, f"40_Journal/{d.isoformat()}.md", f"---\nactuals: {{deep: {planned * 0.5}}}\n---\n")
        cal = ledger.calibration(self.v, DAY, DEFAULT_PARAMS)
        self.assertEqual((cal["deep"]["days"], cal["deep"]["ratio"]), (3, 0.5))
        self.assertEqual(cal["build"]["ratio"], 1.0)  # no actuals: unchanged


if __name__ == "__main__":
    unittest.main()
