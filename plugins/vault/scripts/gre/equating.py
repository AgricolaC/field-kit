#!/usr/bin/env python3
"""
Multi-stage routing and cross-form score equating.

PRD docs/prd/gre-adaptive-prep-kit.md section 5.2 and 5.3.

One equating function serves all three routes. It is anchored on the Hard form
at one scaled point per raw point and extended below the anchor floor by linear
continuation of the anchor slope. Route score ranges are DERIVED from the
routing bands: Section 1 contributes to the 27-item total, so entering a route
already bounds the total on both ends. There are no cap constants here, and
reintroducing one is a defect the test suite is written to catch.
"""

import math
from typing import Callable, Dict, List, Sequence, Tuple

from .rasch import QUADRATURE_POINTS, THETA_MIN, eap_theta

__all__ = [
    "ITEMS",
    "SECTION_1_LENGTH",
    "SECTION_2_LENGTH",
    "ANCHOR_BASE",
    "SECTION_1",
    "SECTION_2",
    "FORMS",
    "ROUTING_BAND",
    "REACHABLE",
    "PUBLISHED_RANGE",
    "route_for_section_1",
    "eap_for_raw",
    "build_equating",
    "score_tables",
    "scaled_score",
]

ITEMS = 27
SECTION_1_LENGTH = 12
SECTION_2_LENGTH = 15
ANCHOR_BASE = 143.0

SECTION_1: List[float] = [142.0] * 2 + [150.0] * 8 + [158.0] * 2
SECTION_2: Dict[str, List[float]] = {
    "easy":   [134.0] * 4 + [142.0] * 8 + [150.0] * 3,
    "medium": [142.0] * 3 + [150.0] * 9 + [158.0] * 3,
    "hard":   [150.0] * 2 + [158.0] * 8 + [166.0] * 5,
}
FORMS: Dict[str, List[float]] = {r: SECTION_1 + p for r, p in SECTION_2.items()}

ROUTING_BAND: Dict[str, Tuple[int, int]] = {
    "easy": (0, 4), "medium": (5, 8), "hard": (9, 12),
}
REACHABLE: Dict[str, Tuple[int, int]] = {
    route: (lo, hi + SECTION_2_LENGTH) for route, (lo, hi) in ROUTING_BAND.items()
}
PUBLISHED_RANGE: Dict[str, Tuple[int, int]] = {
    "easy": (141, 156), "medium": (146, 163), "hard": (152, 170),
}


def route_for_section_1(s1_raw: int) -> str:
    """Which Section 2 pool a Section 1 raw score routes into."""
    if type(s1_raw) is not int:
        raise TypeError("Section 1 raw score must be an integer, got %r" % (type(s1_raw),))
    if not 0 <= s1_raw <= SECTION_1_LENGTH:
        raise ValueError(
            "Section 1 raw score %r outside [0, %d]" % (s1_raw, SECTION_1_LENGTH))
    for route, (lo, hi) in ROUTING_BAND.items():
        if lo <= s1_raw <= hi:
            return route
    raise ValueError("no route for Section 1 raw score %r" % (s1_raw,))


def eap_for_raw(route: str, raw: int, n: int = QUADRATURE_POINTS) -> float:
    if type(raw) is not int:
        raise TypeError("raw score must be an integer, got %r" % (type(raw),))
    form = FORMS[route]
    return eap_theta(form, [1] * raw + [0] * (ITEMS - raw), n)


def build_equating(n: int = QUADRATURE_POINTS) -> Callable[[float], float]:
    """f(theta_hard(r)) = 143 + r, extended below the floor at the anchor slope."""
    spine = [eap_for_raw("hard", r, n) for r in range(ITEMS + 1)]
    slope = 1.0 / (spine[1] - spine[0])
    thetas = [THETA_MIN] + spine
    scores = ([ANCHOR_BASE - slope * (spine[0] - THETA_MIN)]
              + [ANCHOR_BASE + r for r in range(ITEMS + 1)])

    def f_pool(theta: float) -> float:
        if not math.isfinite(theta):
            raise ValueError("theta %r must be a finite real number" % (theta,))
        if theta <= thetas[0]:
            return scores[0]
        for i in range(len(thetas) - 1):
            if theta <= thetas[i + 1]:
                span = thetas[i + 1] - thetas[i]
                return scores[i] + (scores[i + 1] - scores[i]) * (theta - thetas[i]) / span
        return scores[-1]

    return f_pool


def score_tables(n: int = QUADRATURE_POINTS) -> Dict[str, Dict[int, int]]:
    """Every reachable (route, raw) pair mapped to its reported scaled score."""
    f_pool = build_equating(n)
    return {
        route: {r: round(f_pool(eap_for_raw(route, r, n))) for r in range(lo, hi + 1)}
        for route, (lo, hi) in REACHABLE.items()
    }


_TABLES: Dict[str, Dict[int, int]] = score_tables()


def scaled_score(route: str, raw: int) -> int:
    """Reported 130-170 score. Refuses pairs the routing structure cannot produce."""
    if type(raw) is not int:
        raise TypeError("raw score must be an integer, got %r" % (type(raw),))
    if route not in _TABLES:
        raise ValueError("unknown route %r" % (route,))
    if raw not in _TABLES[route]:
        lo, hi = REACHABLE[route]
        raise ValueError(
            "raw %r unreachable on the %s route (reachable %d-%d)" % (raw, route, lo, hi))
    return _TABLES[route][raw]
