"""Fixed, capped narrative-adjustment checklist applied on top of the regression verdict.

The regression number stays dominant: adjustments can only nudge it, at most 5% each, from a
closed list of 5 named factors — never enough to flip a verdict, and never an open-ended
"vibes" layer.
"""
from __future__ import annotations

from dataclasses import dataclass

MAX_ADJUSTMENT_FACTORS = 5
MAX_MAGNITUDE_PCT = 0.05

ALLOWED_FACTOR_NAMES = {
    "injury_history",
    "contract_length_remaining",
    "sell_on_clause",
    "squad_need",
    "release_clause",
}


@dataclass(frozen=True)
class AdjustmentFactor:
    name: str
    direction: str  # "up" or "down"
    magnitude_pct: float

    def __post_init__(self) -> None:
        if self.name not in ALLOWED_FACTOR_NAMES:
            raise ValueError(f"unknown adjustment factor: {self.name!r}")
        if self.direction not in ("up", "down"):
            raise ValueError(f"direction must be 'up' or 'down', got {self.direction!r}")
        if not (0 < self.magnitude_pct <= MAX_MAGNITUDE_PCT):
            raise ValueError(
                f"magnitude_pct must be in (0, {MAX_MAGNITUDE_PCT}], got {self.magnitude_pct}"
            )


def apply_adjustments(predicted_fair_value: float, factors: list[AdjustmentFactor]) -> float:
    if len(factors) > MAX_ADJUSTMENT_FACTORS:
        raise ValueError(
            f"at most {MAX_ADJUSTMENT_FACTORS} adjustment factors allowed, got {len(factors)}"
        )

    seen_names: set[str] = set()
    adjusted = predicted_fair_value
    for factor in factors:
        if factor.name in seen_names:
            raise ValueError(f"duplicate adjustment factor: {factor.name!r}")
        seen_names.add(factor.name)
        sign = 1 if factor.direction == "up" else -1
        adjusted += predicted_fair_value * sign * factor.magnitude_pct
    return adjusted
