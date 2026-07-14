import numpy as np
import pandas as pd
import pytest

from valuation.model import (
    FEATURE_COLUMNS,
    LOW_CONFIDENCE_THRESHOLD,
    fit_valuation_model,
    predict_fair_value,
)


def _synthetic_comparables(n=20):
    """Noiseless data generated from a KNOWN linear formula, so OLS must recover it exactly:
    fee = 10 + 2*age + 5*per90_output - 1*league_tier + 3*is_forward + 6*is_attacking_mid
    (winger is the baseline: is_forward=0, is_attacking_mid=0)
    """
    rng = np.random.default_rng(42)
    ages = rng.uniform(19, 30, n)
    per90 = rng.uniform(0.2, 1.2, n)
    tiers = rng.integers(1, 5, n)  # 1-4
    position_codes = rng.integers(0, 3, n)  # 0=winger, 1=forward, 2=attacking_mid
    positions = ["winger", "forward", "attacking_mid"]
    is_forward = (position_codes == 1).astype(float)
    is_attacking_mid = (position_codes == 2).astype(float)
    fees = 10 + 2 * ages + 5 * per90 - 1 * tiers + 3 * is_forward + 6 * is_attacking_mid

    return pd.DataFrame(
        {
            "player": [f"Synthetic {i}" for i in range(n)],
            "fee_eur_m": fees,
            "age_at_transfer": ages,
            "position": [positions[c] for c in position_codes],
            "league_tier": tiers,
            "per90_output": per90,
            "minutes_basis": ["exact_percentile"] * n,
            "source": ["synthetic"] * n,
        }
    )


def test_fit_recovers_known_linear_relationship():
    df = _synthetic_comparables()
    model = fit_valuation_model(df)

    assert model.intercept == pytest.approx(10, abs=0.1)
    assert model.coefficients["age_at_transfer"] == pytest.approx(2, abs=0.1)
    assert model.coefficients["per90_output"] == pytest.approx(5, abs=0.1)
    assert model.coefficients["league_tier"] == pytest.approx(-1, abs=0.1)
    assert model.coefficients["is_forward"] == pytest.approx(3, abs=0.1)
    assert model.coefficients["is_attacking_mid"] == pytest.approx(6, abs=0.1)


def test_predict_matches_known_formula():
    df = _synthetic_comparables()
    model = fit_valuation_model(df)

    predicted = predict_fair_value(
        model, age_at_transfer=25.0, per90_output=0.8, league_tier=2, position="attacking_mid"
    )
    expected = 10 + 2 * 25.0 + 5 * 0.8 - 1 * 2 + 6 * 1
    assert predicted == pytest.approx(expected, abs=0.5)


def test_low_confidence_flag_true_below_threshold():
    df = _synthetic_comparables(n=11)
    model = fit_valuation_model(df)
    assert model.n_comparables == 11
    assert model.is_low_confidence() is True


def test_low_confidence_flag_false_at_or_above_threshold():
    df = _synthetic_comparables(n=LOW_CONFIDENCE_THRESHOLD)
    model = fit_valuation_model(df)
    assert model.is_low_confidence() is False


def test_predict_rejects_unknown_position():
    df = _synthetic_comparables()
    model = fit_valuation_model(df)
    with pytest.raises(ValueError, match="unknown position"):
        predict_fair_value(
            model, age_at_transfer=25.0, per90_output=0.8, league_tier=2, position="goalkeeper"
        )


def test_feature_columns_are_locked():
    assert FEATURE_COLUMNS == [
        "age_at_transfer",
        "per90_output",
        "league_tier",
        "is_forward",
        "is_attacking_mid",
    ]
