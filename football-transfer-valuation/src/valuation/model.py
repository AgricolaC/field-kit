"""Linear regression valuation model:
fee ~ age + per90_output + league_tier + is_forward + is_attacking_mid.

Plain OLS via numpy.linalg.lstsq, not scikit-learn — the coefficients are a few lines of
inspectable linear algebra, matching the channel's "never a black box" positioning: every verdict
must be explainable on-screen as "here is the equation and here are its coefficients."
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    "age_at_transfer",
    "per90_output",
    "league_tier",
    "is_forward",
    "is_attacking_mid",
]
LOW_CONFIDENCE_THRESHOLD = 15
VALID_POSITIONS = ("winger", "forward", "attacking_mid")


@dataclass
class FittedModel:
    coefficients: dict[str, float]
    intercept: float
    n_comparables: int

    def predict(self, features: dict[str, float]) -> float:
        value = self.intercept
        for name in FEATURE_COLUMNS:
            value += self.coefficients[name] * features[name]
        return value

    def is_low_confidence(self) -> bool:
        return self.n_comparables < LOW_CONFIDENCE_THRESHOLD


def _encode_position(position: str) -> dict[str, int]:
    """One-hot encode position with 'winger' as the baseline (both flags 0)."""
    if position not in VALID_POSITIONS:
        raise ValueError(f"unknown position: {position!r}")
    return {
        "is_forward": 1 if position == "forward" else 0,
        "is_attacking_mid": 1 if position == "attacking_mid" else 0,
    }


def fit_valuation_model(comparables: pd.DataFrame) -> FittedModel:
    df = comparables.copy()
    encoded = df["position"].apply(_encode_position).apply(pd.Series)
    df = pd.concat([df.reset_index(drop=True), encoded.reset_index(drop=True)], axis=1)

    X = df[FEATURE_COLUMNS].to_numpy(dtype=float)
    X = np.column_stack([np.ones(len(X)), X])
    y = df["fee_eur_m"].to_numpy(dtype=float)

    coeffs, *_ = np.linalg.lstsq(X, y, rcond=None)
    intercept = float(coeffs[0])
    feature_coeffs = dict(zip(FEATURE_COLUMNS, (float(c) for c in coeffs[1:])))

    return FittedModel(coefficients=feature_coeffs, intercept=intercept, n_comparables=len(df))


def predict_fair_value(
    model: FittedModel,
    *,
    age_at_transfer: float,
    per90_output: float,
    league_tier: int,
    position: str,
) -> float:
    features = {
        "age_at_transfer": age_at_transfer,
        "per90_output": per90_output,
        "league_tier": league_tier,
        **_encode_position(position),
    }
    return model.predict(features)
