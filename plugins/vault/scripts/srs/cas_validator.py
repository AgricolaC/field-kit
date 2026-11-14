"""
cas_validator.py —— SymPy Computer Algebra System Equivalence Engine.
Tests whether user mathematical derivations in the scratchpad are algebraically
equivalent to model answers/invariants, even if written in different form.
"""

import re
from typing import Tuple, Optional, Dict, Any

try:
    import sympy
    from sympy.parsing.sympy_parser import (
        parse_expr,
        standard_transformations,
        implicit_multiplication_application,
        convert_xor
    )
    SYMPY_AVAILABLE = True
    TRANSFORMATIONS = standard_transformations + (implicit_multiplication_application, convert_xor)
except ImportError:
    SYMPY_AVAILABLE = False
    TRANSFORMATIONS = ()

# Names that keep their SymPy meaning. Every other identifier in a derivation is
# bound to a free Symbol. Without this, SymPy's global namespace resolves `gamma`,
# `beta`, `zeta` to special functions and `N`, `O`, `S`, `Q`, `I`, `E` to
# singletons -- so an RL discount factor gamma became the gamma *function* and the
# parse died instead of comparing.
RESERVED_NAMES = {
    "pi", "sqrt", "exp", "log", "ln", "sin", "cos", "tan", "sec", "csc", "cot",
    "sinh", "cosh", "tanh", "asin", "acos", "atan", "Abs", "Max", "Min",
    "floor", "ceiling", "factorial", "binomial", "oo", "zoo", "nan",
}

# Notation SymPy has no scalar concept for, modelled as undefined functions so
# that structural comparison still works.
FUNCTION_NAMES = {"norm", "norminf", "norm1", "norm2"}

_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_APPLIED_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\s*\(")
_TUPLE_APPLIED_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\s*\([^)]*,")

def _build_local_dict(*cleaned: str) -> Dict[str, Any]:
    """Bind every free identifier to a plain Symbol so SymPy globals cannot hijack it."""
    local: Dict[str, Any] = {name: sympy.Function(name) for name in FUNCTION_NAMES}
    # An identifier applied to multi-argument tuples -- R(s, a) -- is a function. Bound
    # as a Symbol it would parse as multiplication by a tuple and blow up.
    tuple_applied = {n for text in cleaned for n in _TUPLE_APPLIED_RE.findall(text)}
    for name in tuple_applied:
        if name not in RESERVED_NAMES:
            local[name] = sympy.Function(name)

    # Identifiers applied to arguments are functions only if they are not also
    # used as standalone operands/variables elsewhere in the expression (e.g. V in V(V^T V)^{-1}).
    applied = {n for text in cleaned for n in _APPLIED_RE.findall(text)}
    not_applied = set()
    for text in cleaned:
        for m in _IDENT_RE.finditer(text):
            name = m.group(0)
            rest = text[m.end():].lstrip()
            if not rest.startswith("("):
                not_applied.add(name)

    for name in (applied - not_applied):
        if name not in RESERVED_NAMES and name not in local:
            local[name] = sympy.Function(name)

    for text in cleaned:
        for name in _IDENT_RE.findall(text):
            if name not in RESERVED_NAMES and name not in local:
                local[name] = sympy.Symbol(name)
    return local

_SUBSCRIPT_CHARS = {"+": "p", "-": "m", "*": "t", ",": "c"}

def _sanitize_subscript(match: re.Match) -> str:
    """`x_{i+1}` -> `x_ip1`, a single symbol -- not `x_ * (i + 1)`, a product."""
    body = "".join(
        ch if ch.isalnum() else _SUBSCRIPT_CHARS.get(ch, "")
        for ch in match.group(1)
    )
    return "_" + (body or "s")

def clean_latex_for_cas(s: str) -> str:
    """Preprocess LaTeX math string into SymPy-parseable Python syntax."""
    if not s:
        return ""
    # Strip markdown math delimiters
    s = s.strip().replace("$$", "").replace("$", "")

    # Remove formatting tags
    s = re.sub(r"\\left\s*|\\right\s*", "", s)
    s = re.sub(r"\\(?:mathrm|mathbf|text|mathit|mathcal|mathbb|operatorname)\{([^}]+)\}", r"\1", s)
    s = re.sub(r"\\(?:quad|qquad|!|;|,)", " ", s)

    # Norms: \|x\|_\infty -> norminf(x). Must run before brace/subscript rewriting.
    norm_open = r"(?:\\\||\\lVert|\\Vert)"
    norm_close = r"(?:\\\||\\rVert|\\Vert)"
    s = re.sub(norm_open + r"\s*(.+?)\s*" + norm_close + r"_\\infty", r"norminf(\1)", s)
    s = re.sub(norm_open + r"\s*(.+?)\s*" + norm_close + r"_(\d)", r"norm\2(\1)", s)
    s = re.sub(norm_open + r"\s*(.+?)\s*" + norm_close, r"norm(\1)", s)

    # Greek letters commonly used (must run before decorated operators so \beta^* becomes betastar)
    greek = {
        r"\alpha": "alpha", r"\beta": "beta", r"\gamma": "gamma", r"\delta": "delta",
        r"\epsilon": "epsilon", r"\lambda": "lambda_", r"\mu": "mu", r"\pi": "pi",
        r"\sigma": "sigma", r"\theta": "theta", r"\omega": "omega"
    }
    for k, v in greek.items():
        s = re.sub(re.escape(k) + r"(?![a-zA-Z])", v, s)

    # Decorated operators: T^* -> Tstar. Before exponent rewriting, which would
    # otherwise emit `T***` and fail to parse.
    s = re.sub(r"([A-Za-z])\^\{?\\ast\}?", r"\1star", s)
    s = re.sub(r"([A-Za-z])\^\{?\*\}?", r"\1star", s)
    s = re.sub(r"([A-Za-z])\^\{?\\dagger\}?", r"\1dag", s)
    s = re.sub(r"([A-Za-z])\^\{?(?:\\top|T)\}?(?![a-zA-Z])", r"\1tr", s)

    # Convert fractions recursively: \frac{a}{b} -> ((a)/(b))
    depth = 0
    while r"\frac" in s and depth < 10:
        s = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"((\1)/(\2))", s)
        depth += 1

    # Named operators: \dim(V) must not keep its backslash into the parser.
    s = re.sub(r"\\(log|ln|exp|det|tr|dim|rank|ker|im|span|min|max|sin|cos|tan)\b", r"\1", s)

    # Roots
    s = re.sub(r"\\sqrt\{([^{}]+)\}", r"sqrt(\1)", s)
    s = re.sub(r"\\sqrt\b", "sqrt", s)

    # Accents and primes fold into the symbol name: \hat{u} -> uhat, s' -> sprime.
    for accent, suffix in (("hat", "hat"), ("bar", "bar"), ("tilde", "tld"), ("vec", "vec")):
        s = re.sub(r"\\" + accent + r"\{([^{}]+)\}", r"\1" + suffix, s)
        s = re.sub(r"\\" + accent + r"\s+([A-Za-z])", r"\1" + suffix, s)
    s = re.sub(r"([A-Za-z])'", r"\1prime", s)

    # Subscripts collapse into the symbol name, so x_{i+1} stays one symbol.
    s = re.sub(r"_\{([^{}]*)\}", _sanitize_subscript, s)
    s = re.sub(r"_([A-Za-z0-9+*-])", _sanitize_subscript, s)

    # Exponents
    s = re.sub(r"\^\{([^}]+)\}", r"**(\1)", s)
    s = re.sub(r"\^([a-zA-Z0-9*+-])", r"**\1", s)

    # Multiplications
    s = s.replace(r"\cdot", "*").replace(r"\times", "*")

    s = re.sub(r"\\mid\b", ",", s)
    s = re.sub(r"\\infty\b", "oo", s)

    # Clean braces
    s = s.replace("{", "(").replace("}", ")")

    return s.strip()

def _is_scalar_multiple(ratio) -> bool:
    """True only for a finite non-zero numeric ratio. Guards the zoo/nan paths."""
    return bool(
        not ratio.free_symbols
        and ratio.is_finite is not False
        and ratio.is_number
        and ratio != 0
    )

_WORD_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

def _looks_like_prose(raw: str, cleaned: str) -> bool:
    r"""
    Two multi-letter words separated by nothing but space. Every identifier is
    bound to a Symbol, so prose would otherwise parse as a product of symbols and
    report a confident algebraic divergence on a perfectly correct verbal answer.

    Anything carrying a LaTeX command is exempt: `\gamma \|U - V\|_\infty` cleans
    to `gamma norminf(U - V)`, which is two words by that rule but is real maths.
    """
    if "\\" in raw or any(ch in raw for ch in ("=", "^", "_", "<", ">", "+", "*")):
        return False
    prev_end, prev_word = None, ""
    for m in _WORD_RE.finditer(cleaned):
        word = m.group(0)
        if prev_end is not None and len(word) >= 3 and len(prev_word) >= 3:
            if cleaned[prev_end:m.start()].strip() == "":
                return True
        prev_end, prev_word = m.end(), word
    return False

def check_algebraic_equivalence(user_str: str, model_str: str) -> Tuple[Optional[bool], str]:
    """
    Evaluates whether user_str and model_str are algebraically identical.
    Returns: (is_equivalent, detail_message)
      - is_equivalent: True (verified identical), False (differ algebraically), None (non-algebraic / parse skipped)
    """
    if not SYMPY_AVAILABLE:
        return None, "SymPy CAS engine not installed"

    u_clean = clean_latex_for_cas(user_str)
    m_clean = clean_latex_for_cas(model_str)

    if not u_clean or not m_clean:
        return None, "Empty expression"

    if _looks_like_prose(user_str, u_clean) or _looks_like_prose(model_str, m_clean):
        return None, "Prose statement — not an algebraic expression"

    local_dict = _build_local_dict(u_clean, m_clean)

    def _parse(text: str):
        return parse_expr(text, transformations=TRANSFORMATIONS, local_dict=local_dict)

    # Check for equations with '='
    if "=" in u_clean and "=" in m_clean:
        try:
            u_parts = u_clean.split("=", 1)
            m_parts = m_clean.split("=", 1)

            u_diff = sympy.simplify(_parse(u_parts[0]) - _parse(u_parts[1]))
            m_diff = sympy.simplify(_parse(m_parts[0]) - _parse(m_parts[1]))

            # A tautology carries no content, so it cannot certify anything.
            if u_diff == 0 or m_diff == 0:
                if u_diff == 0 and m_diff == 0:
                    return None, "Both sides are tautologies — nothing to verify"
                return False, "One side is a tautology (0 = 0); the other is not"

            diff = sympy.simplify(u_diff - m_diff)
            if diff == 0:
                return True, "Equations are algebraically identical"

            # Check opposite orientation (rhs - lhs)
            if sympy.simplify(u_diff + m_diff) == 0:
                return True, "Equations are algebraically identical (inverted sign)"

            # Check ratio
            ratio = sympy.simplify(u_diff / m_diff)
            if _is_scalar_multiple(ratio):
                return True, f"Equations are equivalent (scaled by {ratio})"

            return False, f"Equations differ algebraically: Δ = {diff}"
        except Exception as e:
            return None, f"Could not parse as algebraic equation: {e}"

    # Single expression comparison
    try:
        diff = sympy.simplify(_parse(u_clean) - _parse(m_clean))

        if diff == 0:
            return True, "Expressions are algebraically identical"
        else:
            return False, f"Expressions differ by: {diff}"
    except Exception as e:
        return None, f"Non-CAS expression ({e})"

_MATH_SPAN_RE = re.compile(r"(?<!\\)\$(?!\s)([^$\n]*?)(?<!\s)(?<!\\)\$")

def extract_math_spans(text: str) -> list:
    """Pull the `$...$` formulas out of a prose answer, longest first."""
    spans = [m.group(1).strip() for m in _MATH_SPAN_RE.finditer(text or "")]
    return sorted({s for s in spans if s}, key=len, reverse=True)

def check_against_answer(user_str: str, answer_markdown: str) -> Tuple[Optional[bool], str]:
    """
    Compare a derivation against a model answer that is usually prose with
    formulas embedded in it. Whole-string comparison is inert on such answers, so
    fall back to matching the derivation against each invariant the answer states.
    """
    direct = check_algebraic_equivalence(user_str, answer_markdown)
    if direct[0] is not None:
        return direct

    spans = extract_math_spans(answer_markdown)
    if not spans:
        return None, "Model answer states no formula to check against"

    divergences = []
    for span in spans:
        verdict, msg = check_algebraic_equivalence(user_str, span)
        if verdict is True:
            return True, f"Matches invariant in model answer: {span}"
        if verdict is False:
            divergences.append(f"{span} ({msg})")

    if divergences:
        return False, "Matches no invariant in the model answer. Closest: " + divergences[0]
    return None, f"No parseable invariant among {len(spans)} formula(s) in model answer"
