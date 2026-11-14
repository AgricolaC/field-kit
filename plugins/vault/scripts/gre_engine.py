#!/usr/bin/env python3
"""
GRE dual-resolution adaptive engine: public entry point.

PRD docs/prd/gre-adaptive-prep-kit.md, ADR 0016. Composition only -- the
psychometrics live in the gre/ package and persistence is not this module's
concern.
"""

from typing import NamedTuple

from gre.equating import (
    ITEMS,
    SECTION_2_LENGTH,
    FORMS,
    route_for_section_1,
    scaled_score,
)
from gre.rasch import eap_estimate
from gre.rating import derive_rating, pacing_flag
from gre.scheduling import clamp_interval, next_review_date

__all__ = [
    "SectionResult",
    "score_section",
    "route_for_section_1",
    "scaled_score",
    "derive_rating",
    "pacing_flag",
    "clamp_interval",
    "next_review_date",
    "eap_estimate",
]


class SectionResult(NamedTuple):
    route: str
    total_raw: int
    theta: float
    standard_error: float
    scaled_score: int


def score_section(s1_raw: int, s2_raw: int) -> SectionResult:
    """Score one 27-item multi-stage section from its two stage raw scores."""
    if type(s1_raw) is not int or type(s2_raw) is not int:
        raise TypeError(
            "raw scores must be integers, got s1=%r, s2=%r"
            % (type(s1_raw).__name__, type(s2_raw).__name__))
    if not 0 <= s2_raw <= SECTION_2_LENGTH:
        raise ValueError(
            "Section 2 raw score %r outside [0, %d]" % (s2_raw, SECTION_2_LENGTH))
    route = route_for_section_1(s1_raw)
    total = s1_raw + s2_raw
    responses = [1] * total + [0] * (ITEMS - total)
    form = FORMS[route]
    theta, standard_error = eap_estimate(form, responses)
    return SectionResult(
        route=route,
        total_raw=total,
        theta=theta,
        standard_error=standard_error,
        scaled_score=scaled_score(route, total),
    )
