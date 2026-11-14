#!/usr/bin/env python3
"""
Total deterministic rating mapper.

PRD docs/prd/gre-adaptive-prep-kit.md section 5.5. Every (result, scaffold_tier,
latency, domain) tuple maps to exactly one FSRS rating with no undefined
interval, so the caller never has to handle a None or an exception on a
well-formed attempt.

Pacing telemetry is deliberately separate from the rating thresholds: the
60-second behavioural circuit breaker in PURSUIT.md section 2 tells the operator
when to flag and advance, and is not the same line as the retention grade.
"""

import math
from typing import Dict, NamedTuple


class PacingThresholds(NamedTuple):
    fast: float        # below this, unassisted correct is EASY
    benchmark: float   # at or below this, unassisted correct is GOOD
    timeout: float     # above this, any correct answer is AGAIN


QUANT_THRESHOLDS = PacingThresholds(fast=40.0, benchmark=80.0, timeout=120.0)
VERBAL_THRESHOLDS = PacingThresholds(fast=25.0, benchmark=60.0, timeout=90.0)

THRESHOLDS: Dict[str, PacingThresholds] = {
    "quant": QUANT_THRESHOLDS,
    "verbal": VERBAL_THRESHOLDS,
}

AGAIN, HARD, GOOD, EASY = 1, 2, 3, 4
MAX_SCAFFOLD_TIER = 4
UNASSISTED, SOCRATIC = 0, 1

__all__ = [
    "PacingThresholds",
    "QUANT_THRESHOLDS",
    "VERBAL_THRESHOLDS",
    "THRESHOLDS",
    "AGAIN", "HARD", "GOOD", "EASY",
    "MAX_SCAFFOLD_TIER",
    "UNASSISTED", "SOCRATIC",
    "derive_rating",
    "pacing_flag",
]


def _thresholds(domain: str) -> PacingThresholds:
    try:
        return THRESHOLDS[domain]
    except KeyError:
        raise ValueError(
            "unknown domain %r; expected one of %s"
            % (domain, sorted(THRESHOLDS))) from None


def _validate(result: int, scaffold_tier: int, latency: float) -> None:
    if type(result) is not int or result not in (0, 1):
        raise ValueError("result %r must be 0 or 1" % (result,))
    if type(scaffold_tier) is not int or scaffold_tier not in (0, 1, 2, 3, 4):
        raise ValueError(
            "scaffold_tier %r outside [0, %d]" % (scaffold_tier, MAX_SCAFFOLD_TIER))
    if not math.isfinite(latency) or latency < 0.0:
        raise ValueError("latency %r must be a non-negative finite real number" % (latency,))


def derive_rating(result: int, scaffold_tier: int, latency: float, domain: str) -> int:
    """Map one interaction to an FSRS rating in {1, 2, 3, 4}."""
    limits = _thresholds(domain)
    _validate(result, scaffold_tier, latency)

    if result == 0:
        return AGAIN
    if scaffold_tier >= 2:
        return AGAIN            # heavy scaffolding earns no retention credit
    if latency > limits.timeout:
        return AGAIN
    if scaffold_tier == SOCRATIC:
        return HARD             # Tier 1 caps at HARD however fast it was
    if latency > limits.benchmark:
        return HARD
    if latency >= limits.fast:
        return GOOD
    return EASY


def pacing_flag(latency: float, domain: str, aborted: bool = False) -> str:
    """Telemetry label for attempts.pacing_flag. Independent of the rating."""
    limits = _thresholds(domain)
    if not math.isfinite(latency) or latency < 0.0:
        raise ValueError("latency %r must be a non-negative finite real number" % (latency,))
    if aborted:
        return "aborted"
    if latency > limits.timeout:
        return "timeout"
    if latency > limits.benchmark:
        return "slow"
    if latency >= limits.fast:
        return "on_pace"
    return "fast"
