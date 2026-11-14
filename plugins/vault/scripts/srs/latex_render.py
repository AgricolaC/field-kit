"""
latex_render.py —— Terminal Unicode LaTeX Renderer & KaTeX Exporter.
Converts LaTeX mathematical markup ($...$, $$...$$) into readable, high-fidelity
Unicode math for terminal display, and provides a standalone KaTeX HTML generator.
"""

import re
import html
from typing import Optional

GREEK_LOWER = {
    r"\alpha": "α", r"\beta": "β", r"\gamma": "γ", r"\delta": "δ",
    r"\epsilon": "ε", r"\varepsilon": "ε", r"\zeta": "ζ", r"\eta": "η",
    r"\theta": "θ", r"\vartheta": "ϑ", r"\iota": "ι", r"\kappa": "κ",
    r"\lambda": "λ", r"\mu": "μ", r"\nu": "ν", r"\xi": "ξ",
    r"\pi": "π", r"\varpi": "ϖ", r"\rho": "ρ", r"\varrho": "ϱ",
    r"\sigma": "σ", r"\varsigma": "ς", r"\tau": "τ", r"\upsilon": "υ",
    r"\phi": "φ", r"\varphi": "ϕ", r"\chi": "χ", r"\psi": "ψ",
    r"\omega": "ω"
}

GREEK_UPPER = {
    r"\Gamma": "Γ", r"\Delta": "Δ", r"\Theta": "Θ", r"\Lambda": "Λ",
    r"\Xi": "Ξ", r"\Pi": "Π", r"\Sigma": "Σ", r"\Upsilon": "Υ",
    r"\Phi": "Φ", r"\Psi": "Ψ", r"\Omega": "Ω"
}

MATHBB = {
    r"\mathbb{R}": "ℝ", r"\mathbb{C}": "ℂ", r"\mathbb{N}": "ℕ",
    r"\mathbb{Z}": "ℤ", r"\mathbb{Q}": "ℚ", r"\mathbb{E}": "𝔼",
    r"\mathbb{P}": "ℙ", r"\mathbb{H}": "ℍ", r"\mathbb{F}": "𝔽"
}

MATHCAL = {
    r"\mathcal{S}": "𝓢", r"\mathcal{A}": "𝓐", r"\mathcal{T}": "𝓣",
    r"\mathcal{P}": "𝓟", r"\mathcal{R}": "𝓡", r"\mathcal{V}": "𝓥",
    r"\mathcal{L}": "𝓛", r"\mathcal{H}": "𝓗", r"\mathcal{N}": "𝓝",
    r"\mathcal{O}": "𝓞", r"\mathcal{X}": "𝓧", r"\mathcal{Y}": "𝓨",
    r"\mathcal{D}": "𝓓", r"\mathcal{B}": "𝓑", r"\mathcal{C}": "𝓒",
    r"\mathcal{M}": "𝓜", r"\mathcal{K}": "𝓚", r"\mathcal{F}": "𝓕",
    r"\mathcal{U}": "𝓤", r"\mathcal{W}": "𝓦", r"\mathcal{Q}": "𝓠"
}

OPERATORS = {
    r"\sum": "∑", r"\prod": "∏", r"\int": "∫", r"\iint": "∬",
    r"\partial": "∂", r"\nabla": "∇", r"\infty": "∞",
    r"\le": "≤", r"\leq": "≤", r"\ge": "≥", r"\geq": "≥",
    r"\ne": "≠", r"\neq": "≠", r"\approx": "≈", r"\equiv": "≡",
    r"\sim": "∼", r"\simeq": "≃", r"\propto": "∝",
    r"\in": "∈", r"\notin": "∉", r"\subset": "⊂", r"\subseteq": "⊆",
    r"\cap": "∩", r"\cup": "∪", r"\emptyset": "∅",
    r"\forall": "∀", r"\exists": "∃", r"\nexists": "∄",
    r"\to": "→", r"\rightarrow": "→", r"\leftarrow": "←",
    r"\implies": "⟹", r"\impliedby": "⟸", r"\iff": "⟺",
    r"\times": "×", r"\cdot": "·", r"\circ": "∘", r"\otimes": "⊗",
    r"\pm": "±", r"\mp": "∓", r"\bot": "⊥", r"\top": "⊤",
    r"\Vert": "‖", r"\|": "‖", r"\parallel": "∥",
    r"\langle": "⟨", r"\rangle": "⟩",
    r"\dagger": "†", r"\star": "⋆", r"\ast": "∗"
}

SUPERSCRIPTS = {
    "0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴",
    "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹",
    "+": "⁺", "-": "⁻", "=": "⁼", "(": "⁽", ")": "⁾",
    "T": "ᵀ", "t": "ᵗ", "*": "⁎", "k": "ᵏ", "n": "ⁿ",
    "i": "ⁱ", "j": "ʲ", "m": "ᵐ", "d": "ᵈ", "x": "ˣ",
    "y": "ʸ", "a": "ᵃ", "b": "ᵇ", "c": "ᶜ", "p": "ᵖ"
}

SUBSCRIPTS = {
    "0": "₀", "1": "₁", "2": "₂", "3": "₃", "4": "₄",
    "5": "₅", "6": "₆", "7": "₇", "8": "₈", "9": "₉",
    "+": "₊", "-": "₋", "=": "₌", "(": "₍", ")": "₎",
    "a": "ₐ", "e": "ₑ", "h": "ₕ", "i": "ᵢ", "j": "ⱼ",
    "k": "ₖ", "l": "ₗ", "m": "ₘ", "n": "ₙ", "o": "ₒ",
    "p": "ₚ", "r": "ᵣ", "s": "ₛ", "t": "ₜ", "u": "ᵤ",
    "v": "ᵥ", "x": "ₓ", "*": "⁎"
}

def _convert_superscripts(match: re.Match) -> str:
    content = match.group(1)
    if not content:
        return "^"
    converted = "".join(SUPERSCRIPTS.get(ch, f"^{ch}") for ch in content)
    if "^^" in converted:
        return f"^{content}"
    return converted

def _convert_subscripts(match: re.Match) -> str:
    content = match.group(1)
    if not content:
        return "_"
    if content == r"\infty":
        return "_∞"
    converted = "".join(SUBSCRIPTS.get(ch, f"_{ch}") for ch in content)
    if "__" in converted:
        return f"_{content}"
    return converted

def _name_boundary(command: str) -> str:
    """Trailing-letter commands need `\\pi` not to fire inside `\\pizza`; symbolic
    ones like `\\|` must still fire in `\\|U`, where that lookahead blocked them."""
    return r"(?![a-zA-Z])" if command[-1].isalpha() else ""

def transliterate_math(expr: str) -> str:
    s = expr.strip()
    s = re.sub(r"\\left\s*", "", s)
    s = re.sub(r"\\right\s*", "", s)
    s = re.sub(r"\\quad\b", "  ", s)
    s = re.sub(r"\\qquad\b", "    ", s)
    s = re.sub(r"\\,", " ", s)
    s = re.sub(r"\\;", " ", s)
    s = re.sub(r"\\!", "", s)

    s = re.sub(r"\\(?:text|mathrm|mathbf|mathit)\{([^}]+)\}", r"\1", s)
    s = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"(\1 / \2)", s)
    s = re.sub(r"\\sqrt\{([^{}]+)\}", r"√(\1)", s)
    s = re.sub(r"\\sqrt\b", "√", s)

    for k, v in MATHBB.items():
        s = s.replace(k, v)
    for k, v in MATHCAL.items():
        s = s.replace(k, v)

    for table in (GREEK_LOWER, GREEK_UPPER, OPERATORS):
        for k, v in table.items():
            s = re.sub(re.escape(k) + _name_boundary(k), v, s)

    s = re.sub(r"\\(?:arg)?max\b", "max", s)
    s = re.sub(r"\\(?:arg)?min\b", "min", s)
    s = re.sub(r"\\(?:log|ln|exp|det|tr|dim|rank|ker|span)\b", lambda m: m.group(0)[1:], s)

    s = re.sub(r"\^\{([^}]+)\}", _convert_superscripts, s)
    s = re.sub(r"\^([a-zA-Z0-9*+-])", _convert_superscripts, s)

    s = re.sub(r"_\{([^}]+)\}", _convert_subscripts, s)
    s = re.sub(r"_([a-zA-Z0-9*+-])", _convert_subscripts, s)

    s = re.sub(r"\{([a-zA-Z0-9α-ωΑ-Ω])\}", r"\1", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()

def render_markdown_math(text: str) -> str:
    if not text:
        return ""
    def _replace_block(m):
        return "\n  " + transliterate_math(m.group(1)) + "\n"
    res = re.sub(r"\$\$(.*?)\$\$", _replace_block, text, flags=re.DOTALL)
    def _replace_inline(m):
        return transliterate_math(m.group(1))
    # Math spans may not straddle a line, hold a bare `$`, or start/end on
    # whitespace. Without that guard "costs $5 and $10" reads as one math span
    # and the prose between the dollar signs is silently destroyed.
    res = re.sub(r"(?<!\\)\$(?!\s)([^$\n]*?)(?<!\s)(?<!\\)\$", _replace_inline, res)
    return res

def export_katex_html(question: str, scratchpad: str = "", answer: Optional[str] = None, title: str = "Lifelong Learning Card") -> str:
    # KaTeX reads textContent, so escaping is both the XSS fix and the
    # correctness fix: unescaped `$a<b$` makes the browser swallow `<b$ ... $b>`
    # as a bogus tag and delete the prose in between.
    question = html.escape(question or "")
    scratchpad = html.escape(scratchpad or "")
    answer = html.escape(answer) if answer else answer
    title = html.escape(title or "")

    ans_html = f'''
    <div class="card answer-card">
        <div class="section-title">Model Solution</div>
        <div class="content">{answer}</div>
    </div>
    ''' if answer else ''

    scratch_html = f'''
    <div class="card scratch-card">
        <div class="section-title">Your Derivation Scratchpad</div>
        <div class="content">{scratchpad}</div>
    </div>
    ''' if scratchpad else ''

    return f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.css">
    <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.js"></script>
    <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/contrib/auto-render.min.js"
        onload="renderMathInElement(document.body, {{
            delimiters: [
                {{left: '$$', right: '$$', display: true}},
                {{left: '$', right: '$', display: false}}
            ]
        }});"></script>
    <style>
        body {{
            background-color: #0f172a;
            color: #f8fafc;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
            margin: 0;
            padding: 30px;
            line-height: 1.6;
        }}
        .container {{
            max-width: 800px;
            margin: 0 auto;
        }}
        h1 {{
            font-size: 1.4rem;
            color: #94a3b8;
            border-bottom: 1px solid #334155;
            padding-bottom: 10px;
            margin-bottom: 25px;
        }}
        .card {{
            background: #1e293b;
            border-radius: 8px;
            border: 1px solid #334155;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.3);
        }}
        .section-title {{
            font-size: 0.9rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: #38bdf8;
            font-weight: 600;
            margin-bottom: 12px;
        }}
        .scratch-card {{
            border-left: 4px solid #a855f7;
        }}
        .answer-card {{
            border-left: 4px solid #34d399;
        }}
        .content {{
            font-size: 1.15rem;
            white-space: pre-wrap;
        }}
        .footer {{
            margin-top: 30px;
            font-size: 0.8rem;
            color: #64748b;
            text-align: center;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>{title}</h1>
        <div class="card">
            <div class="section-title">Question</div>
            <div class="content">{question}</div>
        </div>
        {scratch_html}
        {ans_html}
        <div class="footer">Lifelong Learning Engine • FSRS-5 Operational Substrate</div>
    </div>
</body>
</html>'''
