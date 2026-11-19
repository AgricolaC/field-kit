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
        base = ledger.day_shape(self.v, DAY, DEFAULT_PARAMS)["minutes"]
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

    def test_zero_capacity_override_and_study_budget_ignored_by_planned_capacity(self):
        # study-budget is owned exclusively by Context.day_budget; planned_capacity ignores it.
        baseline = self.cap()["containers"]["retrieval"]
        write(self.v, f"40_Journal/{DAY.isoformat()}.md", "---\nstudy-budget: 0\n---\n")
        self.assertEqual(self.cap()["containers"]["retrieval"], baseline)
        write(self.v, f"40_Journal/{DAY.isoformat()}.md", "---\ncapacity: {retrieval: 0}\n---\n")
        self.assertEqual(self.cap()["containers"]["retrieval"], 0.0)

    def test_calibration_needs_enough_days_and_is_clamped(self):
        for i in range(1, 4):
            d = DAY - datetime.timedelta(days=i)
            planned = ledger.planned_capacity(self.v, d, DEFAULT_PARAMS)["containers"]["deep"]
            write(self.v, f"40_Journal/{d.isoformat()}.md", f"---\nactuals: {{deep: {planned * 0.5}}}\n---\n")
        cal = ledger.calibration(self.v, DAY, DEFAULT_PARAMS)
        self.assertEqual((cal["deep"]["days"], cal["deep"]["ratio"]), (3, 0.5))
        self.assertEqual(cal["build"]["ratio"], 1.0)  # no actuals: unchanged


class ProfileDefaultsTests(unittest.TestCase):
    def test_profile_shares_sum_to_one_and_use_known_containers(self):
        profiles = DEFAULT_PARAMS.day_profiles
        self.assertEqual(set(profiles), {"study", "ship", "drill", "ember", "forge", "pitstop"})
        for name, spec in profiles.items():
            shares = spec["shares"]
            self.assertEqual(set(shares), set(ledger.CONTAINERS), name)
            self.assertAlmostEqual(sum(shares.values()), 1.0, places=9, msg=name)
            for v in shares.values():
                self.assertGreaterEqual(v, 0.0)
        no_new = {name for name, spec in profiles.items() if spec["no_new_items"]}
        self.assertEqual(no_new, {"ship", "ember"})
        self.assertEqual(profiles["study"]["mode_target"], {"modes": ("generate", "solve"), "min_share": 0.40})
        self.assertEqual(profiles["ship"]["mode_target"], {"modes": ("generate",), "min_share": 0.70})
        self.assertEqual(profiles["drill"]["mode_target"], {"modes": ("solve",), "min_share": 0.50})
        for name in ("ember", "forge", "pitstop"):
            self.assertIsNone(profiles[name]["mode_target"], name)

    def test_day_loads_and_study_floor_and_deep_modes(self):
        self.assertEqual(
            DEFAULT_PARAMS.day_loads,
            {"floor": 180.0, "cruise": 300.0, "surge": 420.0, "siege": 540.0},
        )
        self.assertEqual(DEFAULT_PARAMS.default_profile, "study")
        self.assertEqual(DEFAULT_PARAMS.default_load, "cruise")
        self.assertEqual(DEFAULT_PARAMS.study_floor_minutes, 120.0)
        self.assertEqual(DEFAULT_PARAMS.deep_modes, ("absorb", "generate", "solve"))


class DayShapeTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.v = Path(self._tmp.name)
        write(self.v, "00_Life_Atlas.md", "---\ntype: atlas\n---\n")

    def tearDown(self):
        self._tmp.cleanup()

    def test_shape_minutes_study_cruise_and_forge_and_pitstop_floor(self):
        cfg = ledger.load_config(self.v, DEFAULT_PARAMS)
        self.assertEqual(
            ledger.shape_minutes(cfg, "study", "cruise"),
            {"deep": 210.0, "retrieval": 60.0, "build": 15.0, "maintenance": 15.0},
        )
        forge = ledger.shape_minutes(cfg, "forge", "floor")
        self.assertEqual(forge, {"deep": 85.7, "retrieval": 34.3, "build": 42.0, "maintenance": 18.0})
        self.assertAlmostEqual(sum(forge.values()), 180.0, places=5)

        pitstop = ledger.shape_minutes(cfg, "pitstop", "floor")
        self.assertEqual(pitstop, {"deep": 85.7, "retrieval": 34.3, "build": 0.0, "maintenance": 60.0})
        self.assertAlmostEqual(sum(pitstop.values()), 180.0, places=5)

    def test_day_shape_legacy_day_kind_precedence_and_defaults(self):
        write(self.v, f"40_Journal/{DAY.isoformat()}.md", "---\nday-kind: campus\n---\n")
        shape = ledger.day_shape(self.v, DAY, DEFAULT_PARAMS)
        self.assertEqual(shape["minutes"], DEFAULT_PARAMS.day_kind_defaults["campus"])
        self.assertEqual(shape["legacy_kind"], "campus")
        self.assertIsNone(shape["profile"])
        self.assertIsNone(shape["load"])
        self.assertFalse(shape["no_new_items"])
        self.assertIsNone(shape["mode_target"])

        cap = ledger.planned_capacity(self.v, DAY, DEFAULT_PARAMS)
        self.assertEqual(cap["day_kind"], "campus")
        self.assertIsNone(cap["profile"])
        self.assertIsNone(cap["load"])

    def test_day_shape_partial_daily_override_and_typo_fallback(self):
        write(self.v, f"40_Journal/{DAY.isoformat()}.md", "---\nday-load: surge\n---\n")
        shape = ledger.day_shape(self.v, DAY, DEFAULT_PARAMS)
        self.assertEqual(shape["profile"], "study")
        self.assertEqual(shape["load"], "surge")
        self.assertIsNone(shape["legacy_kind"])
        self.assertAlmostEqual(sum(shape["minutes"].values()), 420.0, places=5)

        write(self.v, f"40_Journal/{DAY.isoformat()}.md", "---\nday-profile: shipp\n---\n")
        bad = ledger.day_shape(self.v, DAY, DEFAULT_PARAMS)
        self.assertEqual(bad["profile"], "study")
        self.assertEqual(bad["load"], "cruise")
        self.assertIn("fallback", bad["source"].lower())

    def test_atlas_overrides_under_120_load_and_non_summing_profile_fallback(self):
        write(self.v, "00_Life_Atlas.md", """
            ---
            type: atlas
            day-loads:
              floor: 90
              invalid: -10
            day-profiles:
              study:
                deep: 0.9
            weekday-profiles:
              thu: forge
            weekday-loads:
              thu: floor
            ---
            """)
        cfg = ledger.load_config(self.v, DEFAULT_PARAMS)
        self.assertEqual(cfg["day_loads"]["floor"], 90.0)
        self.assertNotIn("invalid", cfg["day_loads"])
        # Non-summing study override fell back to default shares
        self.assertEqual(cfg["day_profiles"]["study"]["shares"], DEFAULT_PARAMS.day_profiles["study"]["shares"])

        shape = ledger.day_shape(self.v, DAY, DEFAULT_PARAMS, config=cfg)
        self.assertEqual((shape["profile"], shape["load"]), ("forge", "floor"))
        mins = shape["minutes"]
        self.assertAlmostEqual(sum(mins.values()), 90.0, places=5)
        self.assertGreaterEqual(mins["build"], 0.0)
        self.assertGreaterEqual(mins["maintenance"], 0.0)
        self.assertAlmostEqual(mins["deep"] + mins["retrieval"], 90.0, places=5)

    def test_load_config_validates_loads_no_new_items_and_mode_target(self):
        write(self.v, "00_Life_Atlas.md", """
            ---
            type: atlas
            day-loads:
              big: .inf
              nan_load: .nan
            day-profiles:
              study:
                shares: {deep: 0.7, retrieval: 0.2, build: 0.05, maintenance: 0.05}
                no_new_items: "false"
                mode_target:
                  min_share: "0.4"
              bad_mt:
                shares: {deep: 0.7, retrieval: 0.2, build: 0.05, maintenance: 0.05}
                no_new_items: true
                mode_target:
                  modes: [bogus]
                  min_share: 0.5
              missing_modes:
                shares: {deep: 0.7, retrieval: 0.2, build: 0.05, maintenance: 0.05}
                mode_target:
                  min_share: 0.5
            ---
            """)
        cfg = ledger.load_config(self.v, DEFAULT_PARAMS)
        self.assertNotIn("big", cfg["day_loads"])
        self.assertNotIn("nan_load", cfg["day_loads"])
        self.assertFalse(cfg["day_profiles"]["study"]["no_new_items"])
        self.assertEqual(
            cfg["day_profiles"]["study"]["mode_target"],
            DEFAULT_PARAMS.day_profiles["study"]["mode_target"],
        )
        self.assertIsNone(cfg["day_profiles"]["bad_mt"]["mode_target"])
        self.assertIsNone(cfg["day_profiles"]["missing_modes"]["mode_target"])
        self.assertGreaterEqual(len(cfg["warnings"]), 4)

    def test_shape_minutes_reconciles_rounding_residual(self):
        cfg = ledger.load_config(self.v, DEFAULT_PARAMS)
        cfg["day_loads"]["odd"] = 77.77
        cfg["day_profiles"]["even_split"] = {
            "shares": {"deep": 0.4, "retrieval": 0.2, "build": 0.2, "maintenance": 0.2},
            "no_new_items": False,
            "mode_target": None,
        }
        mins = ledger.shape_minutes(cfg, "even_split", "odd")
        self.assertAlmostEqual(sum(mins.values()), round(77.77, 1), places=6)
        self.assertEqual(mins, {"deep": 51.9, "retrieval": 25.9, "build": 0.0, "maintenance": 0.0})

        cfg["day_loads"]["tenths"] = 201.0
        cfg["day_profiles"]["quarter"] = {
            "shares": {"deep": 0.5, "retrieval": 0.25, "build": 0.25, "maintenance": 0.0},
            "no_new_items": False,
            "mode_target": None,
        }
        mins2 = ledger.shape_minutes(cfg, "quarter", "tenths")
        self.assertAlmostEqual(sum(mins2.values()), 201.0, places=6)
        self.assertEqual(mins2, {"deep": 100.6, "retrieval": 50.2, "build": 50.2, "maintenance": 0.0})


class DeepModesTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.v = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_read_deep_modes_generation_ratio_and_read_actuals_unchanged(self):
        write(self.v, f"40_Journal/{DAY.isoformat()}.md", """
            ---
            actuals:
              deep: 180
              deep-modes:
                absorb: 60
                generate: 90
            ---
            """)
        modes = ledger.read_deep_modes(self.v, DAY)
        self.assertEqual(modes["absorb"], 60.0)
        self.assertEqual(modes["generate"], 90.0)
        self.assertEqual(modes["unlabelled"], 30.0)
        self.assertAlmostEqual(ledger.generation_ratio(modes), 0.6, places=6)
        self.assertEqual(ledger.read_actuals(self.v, DAY), {"deep": 180.0})

    def test_note_without_deep_modes_returns_all_none(self):
        write(self.v, f"40_Journal/{DAY.isoformat()}.md", "---\nactuals: {deep: 120}\n---\n")
        modes = ledger.read_deep_modes(self.v, DAY)
        self.assertEqual(modes, {"absorb": None, "generate": None, "solve": None, "unlabelled": None})
        self.assertIsNone(ledger.generation_ratio(modes))
        self.assertIsNone(ledger.mode_share(modes, ("generate",)))

        d2 = DAY + datetime.timedelta(days=1)
        modes2 = ledger.read_deep_modes(self.v, d2)
        self.assertEqual(modes2, {"absorb": None, "generate": None, "solve": None, "unlabelled": None})

    def test_mode_share_targets_for_ship_and_drill(self):
        ship_modes = {"absorb": 40.0, "generate": 50.0, "solve": 10.0, "unlabelled": 0.0}
        self.assertAlmostEqual(ledger.generation_ratio(ship_modes), 0.6, places=6)
        self.assertAlmostEqual(ledger.mode_share(ship_modes, ("generate",)), 0.5, places=6)

        drill_modes = {"absorb": 10.0, "generate": 60.0, "solve": 30.0, "unlabelled": 0.0}
        self.assertAlmostEqual(ledger.generation_ratio(drill_modes), 0.9, places=6)
        self.assertAlmostEqual(ledger.mode_share(drill_modes, ("solve",)), 0.3, places=6)


if __name__ == "__main__":
    unittest.main()
