#!/usr/bin/env python3
"""Rasch kernel: probability, EAP, and posterior spread."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gre.rasch import SCALE, eap_estimate, eap_theta, posterior_sd, rasch_probability


class TestRaschProbability(unittest.TestCase):

    def test_equal_ability_and_difficulty_is_a_coin_flip(self):
        self.assertAlmostEqual(rasch_probability(150.0, 150.0), 0.5, places=12)

    def test_scale_constant_places_one_sigma_at_ninety_percent(self):
        # S = sigma * ln(10) is chosen so a 20-point edge gives P = 0.9.
        self.assertAlmostEqual(rasch_probability(170.0, 150.0), 0.9, places=3)

    def test_scale_constant_is_not_elo(self):
        # Elo's 400 would compress this pair to about 0.06 apart.
        spread = rasch_probability(170.0, 134.0) - rasch_probability(170.0, 166.0)
        self.assertGreater(spread, 0.35)
        self.assertEqual(SCALE, 21.0)

    def test_probability_is_monotonic_in_ability(self):
        previous = -1.0
        for theta in range(130, 171):
            p = rasch_probability(float(theta), 150.0)
            self.assertGreater(p, previous)
            previous = p


class TestEapTheta(unittest.TestCase):

    FORM = [150.0] * 27
    HETERO_FORM = [142.0] * 10 + [150.0] * 10 + [158.0] * 7

    def test_raw_score_is_sufficient(self):
        # AC#2: any permutation with the same raw count gives the same theta and SD,
        # even across a heterogeneous form with distinct item difficulties.
        for r in (5, 14, 26):
            resp_a = [1] * r + [0] * (27 - r)
            resp_b = [0] * (27 - r) + [1] * r
            th_a, sd_a = eap_estimate(self.HETERO_FORM, resp_a)
            th_b, sd_b = eap_estimate(self.HETERO_FORM, resp_b)
            self.assertLess(abs(th_a - th_b), 1e-10)
            self.assertLess(abs(sd_a - sd_b), 1e-10)

    def test_estimate_stays_inside_the_scale(self):
        for raw in (0, 13, 27):
            theta = eap_theta(self.FORM, [1] * raw + [0] * (27 - raw))
            self.assertGreaterEqual(theta, 130.0)
            self.assertLessEqual(theta, 170.0)

    def test_estimate_increases_with_raw_score(self):
        previous = -1.0
        for raw in range(28):
            theta = eap_theta(self.FORM, [1] * raw + [0] * (27 - raw))
            self.assertGreater(theta, previous)
            previous = theta

    def test_empty_response_vector_returns_the_prior_mean(self):
        self.assertAlmostEqual(eap_theta([], []), 150.0, places=6)

    def test_invalid_responses_raise_value_error(self):
        # Fail-closed: length mismatch or non-binary elements must raise
        with self.assertRaises(ValueError):
            eap_theta(self.FORM, [1] * 12)
        with self.assertRaises(ValueError):
            eap_theta(self.FORM, [2] * 27)
        with self.assertRaises(ValueError):
            eap_theta(self.FORM, [-1] * 27)
        with self.assertRaises(ValueError):
            eap_theta(self.FORM, [True] * 27)
        with self.assertRaises(ValueError):
            eap_theta(self.FORM, ["1"] * 27)


class TestPosteriorSd(unittest.TestCase):

    FORM = [150.0] * 27

    def test_spread_is_positive_and_below_the_prior(self):
        sd = posterior_sd(self.FORM, [1] * 14 + [0] * 13)
        self.assertGreater(sd, 0.0)
        self.assertLess(sd, 9.0)

    def test_no_data_returns_the_truncated_prior_spread(self):
        # The prior is evaluated on [130, 170], which is only +-2.22 sigma, so
        # the truncated spread is 8.28 rather than the nominal 9.0.
        self.assertAlmostEqual(posterior_sd([], []), 8.2757, places=3)

    def test_single_pass_estimate_matches_individual_functions(self):
        responses = [1] * 18 + [0] * 9
        theta, sd = eap_estimate(self.FORM, responses)
        self.assertAlmostEqual(theta, eap_theta(self.FORM, responses), places=12)
        self.assertAlmostEqual(sd, posterior_sd(self.FORM, responses), places=12)


if __name__ == "__main__":
    unittest.main()
