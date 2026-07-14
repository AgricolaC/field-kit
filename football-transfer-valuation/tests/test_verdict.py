import pytest

from valuation.adjustments import AdjustmentFactor
from valuation.model import FittedModel
from valuation.verdict import compute_verdict


def _flat_model(n_comparables=20):
    """A model whose prediction is always exactly 50, regardless of input, for
    arithmetic clarity in these tests."""
    return FittedModel(
        coefficients={
            "age_at_transfer": 0.0,
            "per90_output": 0.0,
            "league_tier": 0.0,
            "is_forward": 0.0,
            "is_attacking_mid": 0.0,
        },
        intercept=50.0,
        n_comparables=n_comparables,
    )


def test_verdict_with_no_adjustments_matches_raw_prediction():
    model = _flat_model()
    verdict = compute_verdict(
        model,
        player="Test Player",
        age_at_transfer=24.0,
        per90_output=0.8,
        league_tier=2,
        position="forward",
        actual_fee_eur_m=50.0,
    )
    assert verdict.predicted_fair_value_eur_m == pytest.approx(50.0)
    assert verdict.adjusted_fair_value_eur_m == pytest.approx(50.0)
    assert verdict.pct_over_under == pytest.approx(0.0)


def test_verdict_flags_overpayment():
    model = _flat_model()
    verdict = compute_verdict(
        model,
        player="Test Player",
        age_at_transfer=24.0,
        per90_output=0.8,
        league_tier=2,
        position="forward",
        actual_fee_eur_m=60.0,  # 20% above the flat 50.0 prediction
    )
    assert verdict.pct_over_under == pytest.approx(0.20)


def test_verdict_applies_adjustments_before_pct_over_under():
    model = _flat_model()
    verdict = compute_verdict(
        model,
        player="Test Player",
        age_at_transfer=24.0,
        per90_output=0.8,
        league_tier=2,
        position="forward",
        actual_fee_eur_m=52.5,
        adjustments=[AdjustmentFactor(name="squad_need", direction="up", magnitude_pct=0.05)],
    )
    # adjusted fair value = 50 * 1.05 = 52.5, so actual fee matches exactly -> 0%
    assert verdict.adjusted_fair_value_eur_m == pytest.approx(52.5)
    assert verdict.pct_over_under == pytest.approx(0.0)


def test_verdict_propagates_low_confidence_flag():
    model = _flat_model(n_comparables=8)
    verdict = compute_verdict(
        model,
        player="Test Player",
        age_at_transfer=24.0,
        per90_output=0.8,
        league_tier=2,
        position="forward",
        actual_fee_eur_m=50.0,
    )
    assert verdict.low_confidence is True
