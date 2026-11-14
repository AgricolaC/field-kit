import unittest
import sys
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = CURRENT_DIR.parent
SRS_DIR = SCRIPTS_DIR / "srs"
if str(SRS_DIR) not in sys.path:
    sys.path.insert(0, str(SRS_DIR))

from latex_render import transliterate_math, render_markdown_math, export_katex_html

class TestLatexRender(unittest.TestCase):
    def test_greek_and_operators(self):
        expr = r"\gamma \|U - V\|_\infty \le \alpha + \beta"
        rendered = transliterate_math(expr)
        self.assertIn("γ", rendered)
        self.assertIn("α", rendered)
        self.assertIn("β", rendered)
        self.assertIn("≤", rendered)
        self.assertIn("‖", rendered)
        self.assertIn("∞", rendered)

    def test_subscripts_and_superscripts(self):
        expr = r"V_{k+1} = \mathcal{T}^* V_k"
        rendered = transliterate_math(expr)
        self.assertIn("𝓣", rendered)
        self.assertIn("⁎", rendered)

    def test_mathbb_and_fractions(self):
        expr = r"x \in \mathbb{R}^d, \quad \frac{a}{b}"
        rendered = transliterate_math(expr)
        self.assertIn("ℝ", rendered)
        self.assertIn("∈", rendered)
        self.assertIn("(a / b)", rendered)

    def test_render_markdown_math(self):
        md = r"What is $\|\mathcal{T}^* U - \mathcal{T}^* V\|_\infty$ in $\mathbb{R}^n$?"
        res = render_markdown_math(md)
        self.assertNotIn(r"\mathcal{T}", res)
        self.assertNotIn(r"\mathbb{R}", res)
        self.assertIn("ℝ", res)

    def test_export_katex_html(self):
        html = export_katex_html(r"Solve $x^2 + y^2 = 1$", scratchpad=r"Let $x = \cos \theta$", answer="Unit circle")
        self.assertIn("katex.min.js", html)
        self.assertIn("Unit circle", html)
        self.assertIn(r"Let $x = \cos \theta$", html)

if __name__ == "__main__":
    unittest.main()
