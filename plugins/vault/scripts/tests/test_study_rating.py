"""tests/test_study_rating.py —— Unit tests for study.rating."""

import math
import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from study.params import DEFAULT_PARAMS, StudyParams
from study.rating import (
    derive_rating,
    split_latency,
    validate_verdict,
    verdict_from_dict,
)
from study.types import Verdict


class TestStudyRatingValidation(unittest.TestCase):
    def test_valid_verdicts(self):
        v1 = Verdict(result="correct", hints_used=0, latency_s=5.0)
        validate_verdict(v1)

        v2 = Verdict(
            result="wrong",
            hints_used=2,
            latency_s=15.0,
            error_class="concept",
            bug_type=None,
        )
        validate_verdict(v2)

        v3 = Verdict(
            result="partial",
            hints_used=1,
            latency_s=25.0,
            error_class="execution",
            bug_type=3,
        )
        validate_verdict(v3)

    def test_invalid_result(self):
        for bad_result in ["passed", "fail", "", 123, None]:
            v = Verdict(result=bad_result, hints_used=0, latency_s=1.0)
            with self.assertRaises(ValueError):
                validate_verdict(v)

    def test_invalid_hints_used(self):
        for bad_hints in [-1, 4, 10, "1", 1.5, True, False, None]:
            v = Verdict(result="correct", hints_used=bad_hints, latency_s=1.0)
            with self.assertRaises(ValueError):
                validate_verdict(v)

    def test_invalid_latency_s(self):
        for bad_latency in [-0.001, -10.0, float("inf"), float("-inf"), float("nan"), "10"]:
            v = Verdict(result="correct", hints_used=0, latency_s=bad_latency)
            with self.assertRaises(ValueError):
                validate_verdict(v)

    def test_invalid_error_class(self):
        for bad_ec in ["syntax", "logic", "other", 123]:
            v = Verdict(result="wrong", hints_used=0, latency_s=1.0, error_class=bad_ec)
            with self.assertRaises(ValueError):
                validate_verdict(v)

    def test_invalid_bug_type(self):
        for bad_bt in [0, 6, -1, "1", 1.5, True]:
            v = Verdict(
                result="wrong",
                hints_used=0,
                latency_s=1.0,
                error_class="execution",
                bug_type=bad_bt,
            )
            with self.assertRaises(ValueError):
                validate_verdict(v)

    def test_bug_type_only_for_execution_error(self):
        # bug_type provided without error_class or with non-execution error_class
        v1 = Verdict(result="wrong", hints_used=0, latency_s=1.0, bug_type=1)
        with self.assertRaises(ValueError):
            validate_verdict(v1)

        v2 = Verdict(
            result="wrong",
            hints_used=0,
            latency_s=1.0,
            error_class="concept",
            bug_type=1,
        )
        with self.assertRaises(ValueError):
            validate_verdict(v2)


class TestDeriveRating(unittest.TestCase):
    def test_unknown_kind_raises(self):
        v = Verdict(result="correct", hints_used=0, latency_s=1.0)
        with self.assertRaises(ValueError):
            derive_rating(v, "unknown_kind")

    def test_matrix_rows(self):
        # 1. wrong -> 1
        self.assertEqual(derive_rating(Verdict(result="wrong", hints_used=0, latency_s=1.0), "card"), 1)
        self.assertEqual(derive_rating(Verdict(result="wrong", hints_used=2, latency_s=100.0), "card"), 1)

        # 2. hints_used >= 2 -> 1
        self.assertEqual(derive_rating(Verdict(result="correct", hints_used=2, latency_s=1.0), "card"), 1)
        self.assertEqual(derive_rating(Verdict(result="partial", hints_used=2, latency_s=1.0), "card"), 1)
        self.assertEqual(derive_rating(Verdict(result="correct", hints_used=3, latency_s=1.0), "card"), 1)

        # 3. partial (hints_used < 2) -> 2
        self.assertEqual(derive_rating(Verdict(result="partial", hints_used=0, latency_s=1.0), "card"), 2)
        self.assertEqual(derive_rating(Verdict(result="partial", hints_used=1, latency_s=1.0), "card"), 2)

        # 4. correct with 1 hint -> 2
        self.assertEqual(derive_rating(Verdict(result="correct", hints_used=1, latency_s=1.0), "card"), 2)

        # 5. correct, 0 hints, latency <= fast -> 4
        self.assertEqual(derive_rating(Verdict(result="correct", hints_used=0, latency_s=2.0), "card"), 4)

        # 6. correct, 0 hints, latency <= benchmark -> 3
        self.assertEqual(derive_rating(Verdict(result="correct", hints_used=0, latency_s=8.0), "card"), 3)

        # 7. anything else (correct, 0 hints, latency > benchmark) -> 2
        self.assertEqual(derive_rating(Verdict(result="correct", hints_used=0, latency_s=15.0), "card"), 2)

    def test_boundaries_for_all_kinds(self):
        # card: fast=4.0, benchmark=10.0
        # concept: fast=60.0, benchmark=180.0
        # problem: fast=300.0, benchmark=900.0
        for kind in ["card", "concept", "problem"]:
            thresh = DEFAULT_PARAMS.latency[kind]
            fast = thresh.fast
            benchmark = thresh.benchmark

            # == fast -> 4
            self.assertEqual(
                derive_rating(Verdict(result="correct", hints_used=0, latency_s=fast), kind),
                4,
            )
            # == benchmark -> 3
            self.assertEqual(
                derive_rating(Verdict(result="correct", hints_used=0, latency_s=benchmark), kind),
                3,
            )
            # benchmark + 0.001 -> 2
            self.assertEqual(
                derive_rating(Verdict(result="correct", hints_used=0, latency_s=benchmark + 0.001), kind),
                2,
            )


class TestSplitLatency(unittest.TestCase):
    def test_split_latency_defaults(self):
        # card: 0.75, concept: 3.0 -> total cost 3.75
        # 15.0 * (0.75 / 3.75) = 3.0, 15.0 * (3.0 / 3.75) = 12.0
        card_cost = DEFAULT_PARAMS.cost("card")
        concept_cost = DEFAULT_PARAMS.cost("concept")
        total_cost = card_cost + concept_cost
        total_s = 15.0
        parts = split_latency(total_s, ["card", "concept"])
        self.assertEqual(len(parts), 2)
        self.assertAlmostEqual(parts[0], total_s * (card_cost / total_cost))
        self.assertAlmostEqual(parts[1], total_s * (concept_cost / total_cost))
        self.assertAlmostEqual(sum(parts), total_s)

    def test_split_latency_empty(self):
        self.assertEqual(split_latency(10.0, ()), ())

    def test_split_latency_single(self):
        self.assertEqual(split_latency(42.5, ["problem"]), (42.5,))


class TestVerdictFromDict(unittest.TestCase):
    def test_verdict_from_dict_success(self):
        d = {"result": "correct"}
        v = verdict_from_dict(d)
        self.assertEqual(v.result, "correct")
        self.assertEqual(v.hints_used, 0)
        self.assertEqual(v.latency_s, 0.0)
        self.assertIsNone(v.error_class)
        self.assertIsNone(v.bug_type)

    def test_verdict_from_dict_all_fields(self):
        d = {
            "result": "partial",
            "hints_used": 1,
            "latency_s": 12.5,
            "error_class": "execution",
            "bug_type": 2,
        }
        v = verdict_from_dict(d)
        self.assertEqual(v.result, "partial")
        self.assertEqual(v.hints_used, 1)
        self.assertEqual(v.latency_s, 12.5)
        self.assertEqual(v.error_class, "execution")
        self.assertEqual(v.bug_type, 2)

    def test_verdict_from_dict_missing_result(self):
        with self.assertRaises(ValueError):
            verdict_from_dict({"hints_used": 0})

    def test_verdict_from_dict_unknown_key(self):
        with self.assertRaises(ValueError):
            verdict_from_dict({"result": "correct", "extra_key": 123})


if __name__ == "__main__":
    unittest.main()
