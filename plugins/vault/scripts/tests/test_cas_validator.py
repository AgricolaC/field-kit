import unittest
import sys
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = CURRENT_DIR.parent
SRS_DIR = SCRIPTS_DIR / "srs"
if str(SRS_DIR) not in sys.path:
    sys.path.insert(0, str(SRS_DIR))

from cas_validator import check_algebraic_equivalence, clean_latex_for_cas

class TestCASValidator(unittest.TestCase):
    def test_expression_equivalence(self):
        user = r"\frac{1}{2} x^2 + y"
        model = r"y + 0.5 \cdot x^2"
        equiv, msg = check_algebraic_equivalence(user, model)
        self.assertTrue(equiv)

    def test_factored_polynomial(self):
        user = r"(x - 2)(x + 2)"
        model = r"x^2 - 4"
        equiv, msg = check_algebraic_equivalence(user, model)
        self.assertTrue(equiv)

    def test_equation_equivalence(self):
        user = r"y = 2x + 4"
        model = r"y - 2x = 4"
        equiv, msg = check_algebraic_equivalence(user, model)
        self.assertTrue(equiv)

    def test_inequivalent_expressions(self):
        user = r"x^2 + 1"
        model = r"x^2 - 1"
        equiv, msg = check_algebraic_equivalence(user, model)
        self.assertFalse(equiv)

    def test_non_cas_fallback(self):
        user = "The Banach Fixed-Point Theorem"
        model = "Banach Fixed-Point"
        equiv, msg = check_algebraic_equivalence(user, model)
        self.assertIsNone(equiv)

if __name__ == "__main__":
    unittest.main()
