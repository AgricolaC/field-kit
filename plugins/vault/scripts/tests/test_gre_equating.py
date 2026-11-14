#!/usr/bin/env python3
"""
test_gre_equating.py -- Psychometric verification of the GRE MST scoring engine.

Derives the raw-to-scaled conversion from the Rasch model in
docs/prd/gre-adaptive-prep-kit.md 5.2-5.3 and ADR 0016, then asserts the
published tables against it. Three separate rounds of review moved the score
collapse rather than removing it (ceiling 26/27, then 25/27, then a floor
collapse at hard raw 9..20) because each acceptance criterion was scoped to
exactly the region its fix covered. So this suite enumerates every reachable
(route, raw) pair with no region excluded, and fails if a cap constant or
per-route adjustment is reintroduced.

Stdlib only: CI installs no Python dependencies.
"""

import math
import re
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
PRD = REPO_ROOT / "docs" / "prd" / "gre-adaptive-prep-kit.md"
ADR = REPO_ROOT / "docs" / "adr" / "0016-gre-dual-resolution-adaptive-engine.md"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gre.rasch import SCALE, eap_theta, rasch_probability
from gre.equating import (
    FORMS,
    PUBLISHED_RANGE,
    REACHABLE,
    eap_for_raw,
    score_tables,
)

TABLES = score_tables()


def parse_prd_tables():
    """Read the three conversion tables back out of the PRD markdown."""
    text = PRD.read_text(encoding="utf-8")
    tables = {}
    for route in ("Hard", "Medium", "Easy"):
        m = re.search(
            r"\*\*" + route + r"-routed Section 2\*\*.*?\n"
            r"\| Raw \|([^\n]*)\|\n\|[^\n]*\n\| \*\*Scaled\*\* \|([^\n]*)\|",
            text, re.S)
        if m is None:
            raise AssertionError("no conversion table for %s route in PRD" % route)
        raws = [int(x) for x in m.group(1).split("|") if x.strip()]
        scaled = [int(x) for x in m.group(2).split("|") if x.strip()]
        if len(raws) != len(scaled):
            raise AssertionError("%s table: %d raw cells vs %d scaled cells"
                                 % (route, len(raws), len(scaled)))
        tables[route.lower()] = dict(zip(raws, scaled))
    return tables


class TestRaschModel(unittest.TestCase):

    def test_scale_constant_separates_the_range(self):
        # Elo's 400 collapses a 40-point scale: it put P(170, 134) at 0.55.
        self.assertAlmostEqual(rasch_probability(150, 150), 0.500, places=3)
        self.assertAlmostEqual(rasch_probability(170, 150), 0.900, places=3)
        self.assertGreater(rasch_probability(170, 134) - rasch_probability(170, 166), 0.35)

    def test_raw_score_is_a_sufficient_statistic(self):
        # 1-PL: the response pattern carries no within-form information. Any
        # scoring rule that claims to reward *which* items were right is noise.
        form = FORMS["hard"]
        missed_hardest = [1] * 26 + [0]
        missed_easiest = [0] + [1] * 26
        self.assertAlmostEqual(eap_theta(form, missed_hardest),
                               eap_theta(form, missed_easiest), places=9)

    def test_harder_form_yields_higher_theta_at_equal_raw(self):
        for raw in range(9, 20):
            self.assertLess(eap_for_raw("easy", raw), eap_for_raw("medium", raw))
            self.assertLess(eap_for_raw("medium", raw), eap_for_raw("hard", raw))


class TestReachableRanges(unittest.TestCase):

    def test_ranges_derive_from_routing_bands(self):
        self.assertEqual(REACHABLE, {"easy": (0, 19), "medium": (5, 23), "hard": (9, 27)})

    def test_every_reachable_pair_is_scored(self):
        self.assertEqual(sum(len(v) for v in TABLES.values()), 58)
        for route, (lo, hi) in REACHABLE.items():
            self.assertEqual(sorted(TABLES[route]), list(range(lo, hi + 1)))

    def test_reported_ranges_are_derived_not_capped(self):
        for route, (lo, hi) in PUBLISHED_RANGE.items():
            keys = sorted(TABLES[route])
            self.assertEqual((TABLES[route][keys[0]], TABLES[route][keys[-1]]), (lo, hi))


class TestMonotonicity(unittest.TestCase):

    def test_zero_defect_ceiling(self):
        self.assertEqual(TABLES["hard"][27], 170)
        self.assertEqual(TABLES["hard"][26], 169)
        self.assertEqual(TABLES["hard"][25], 168)

    def test_170_is_reachable_on_exactly_one_pair(self):
        perfect = [(route, raw) for route in TABLES
                   for raw, s in TABLES[route].items() if s == 170]
        self.assertEqual(perfect, [("hard", 27)])

    def test_hard_route_strictly_monotonic_over_full_range(self):
        # No ceiling collapse and no floor collapse: 19 raws, 19 distinct scores.
        keys = sorted(TABLES["hard"])
        for a, b in zip(keys, keys[1:]):
            self.assertLess(TABLES["hard"][a], TABLES["hard"][b],
                            "hard raw %d and %d share a score" % (a, b))
        self.assertEqual(len(set(TABLES["hard"].values())), 19)

    def test_all_routes_non_decreasing(self):
        for route, table in TABLES.items():
            keys = sorted(table)
            for a, b in zip(keys, keys[1:]):
                self.assertLessEqual(table[a], table[b],
                                     "%s raw %d scores above raw %d" % (route, a, b))

    def test_no_tie_run_exceeds_two_raw_points(self):
        # Ties on easy/medium are psychometric: easy raw 0..4 spans 2.15 theta
        # points, so the posterior cannot resolve them. A longer run is a bug.
        for route, table in TABLES.items():
            keys = sorted(table)
            run = longest = 1
            for a, b in zip(keys, keys[1:]):
                run = run + 1 if table[a] == table[b] else 1
                longest = max(longest, run)
            self.assertLessEqual(longest, 2, "%s has a %d-wide tie run" % (route, longest))

    def test_cross_form_ordering(self):
        for raw in range(9, 20):
            self.assertLess(TABLES["easy"][raw], TABLES["medium"][raw])
            self.assertLess(TABLES["medium"][raw], TABLES["hard"][raw])


class TestNumericalStability(unittest.TestCase):

    def test_tables_are_invariant_to_quadrature_resolution(self):
        # The PRD specifies 41 points. If the published integers depended on
        # that choice they would be an artifact of the grid.
        for n in (401, 1201):
            self.assertEqual(score_tables(n), TABLES, "tables shift at n=%d" % n)


class TestDocumentsMatchTheModel(unittest.TestCase):

    def test_prd_tables_match_the_derivation(self):
        self.assertEqual(parse_prd_tables(), TABLES)

    def test_no_fabricated_ets_attribution(self):
        # ETS publishes no raw-to-scaled conversion for the Shorter GRE.
        for path in (PRD, ADR):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("PowerPrep concordance", text,
                             "%s claims an ETS conversion that does not exist" % path.name)

    def test_no_hardcoded_route_caps(self):
        for path in (PRD, ADR):
            text = path.read_text(encoding="utf-8")
            for stale in (r"ceiling $\le 153$", r"cap at $\le 153$",
                          r"ceiling $\le 162$", r"cap at $\le 162$"):
                self.assertNotIn(stale, text,
                                 "%s reintroduces a cap constant" % path.name)

class TestRouting(unittest.TestCase):

    def test_section_1_bands_route_correctly(self):
        from gre.equating import route_for_section_1
        for s1 in range(0, 5):
            self.assertEqual(route_for_section_1(s1), "easy")
        for s1 in range(5, 9):
            self.assertEqual(route_for_section_1(s1), "medium")
        for s1 in range(9, 13):
            self.assertEqual(route_for_section_1(s1), "hard")

    def test_out_of_range_section_1_is_refused(self):
        from gre.equating import route_for_section_1
        for bad in (-1, 13, 27):
            with self.assertRaises(ValueError):
                route_for_section_1(bad)

    def test_scaled_score_refuses_unreachable_pairs(self):
        from gre.equating import scaled_score
        # A Hard route cannot produce a total below 9: Section 1 scored >= 9.
        with self.assertRaises(ValueError):
            scaled_score("hard", 8)
        with self.assertRaises(ValueError):
            scaled_score("easy", 20)
        self.assertEqual(scaled_score("hard", 27), 170)

    def test_non_finite_ability_is_refused(self):
        from gre.equating import build_equating
        f_pool = build_equating()
        for bad in (float("nan"), float("inf"), float("-inf")):
            with self.assertRaises(ValueError):
                f_pool(bad)

    def test_non_integer_raw_scores_raise_type_error(self):
        from gre.equating import route_for_section_1, scaled_score
        with self.assertRaises(TypeError):
            route_for_section_1(4.5)
        with self.assertRaises(TypeError):
            route_for_section_1("5")
        with self.assertRaises(TypeError):
            scaled_score("hard", 20.5)


if __name__ == "__main__":
    unittest.main()
