"""Orchestrates the regression model and adjustment layer into one published verdict."""
from __future__ import annotations

from dataclasses import dataclass

from valuation.adjustments import AdjustmentFactor, apply_adjustments
from valuation.model import FittedModel, predict_fair_value


@dataclass
class ValuationVerdict:
    player: str
    predicted_fair_value_eur_m: float
    actual_fee_eur_m: float
    adjusted_fair_value_eur_m: float
    pct_over_under: float  # positive = overpaid, negative = underpaid, vs adjusted fair value
    adjustments_applied: list[AdjustmentFactor]
    low_confidence: bool


def compute_verdict(
    model: FittedModel,
    *,
    player: str,
    age_at_transfer: float,
    per90_output: float,
    league_tier: int,
    position: str,
    actual_fee_eur_m: float,
    adjustments: list[AdjustmentFactor] | None = None,
) -> ValuationVerdict:
    adjustments = adjustments or []
    predicted = predict_fair_value(
        model,
        age_at_transfer=age_at_transfer,
        per90_output=per90_output,
        league_tier=league_tier,
        position=position,
    )
    adjusted = apply_adjustments(predicted, adjustments)
    pct_over_under = (actual_fee_eur_m - adjusted) / adjusted

    return ValuationVerdict(
        player=player,
        predicted_fair_value_eur_m=predicted,
        actual_fee_eur_m=actual_fee_eur_m,
        adjusted_fair_value_eur_m=adjusted,
        pct_over_under=pct_over_under,
        adjustments_applied=adjustments,
        low_confidence=model.is_low_confidence(),
    )
