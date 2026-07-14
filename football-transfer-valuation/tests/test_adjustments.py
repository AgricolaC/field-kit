import pytest

from valuation.adjustments import AdjustmentFactor, apply_adjustments


def test_single_up_adjustment_increases_value():
    factor = AdjustmentFactor(name="squad_need", direction="up", magnitude_pct=0.05)
    result = apply_adjustments(100.0, [factor])
    assert result == pytest.approx(105.0)


def test_single_down_adjustment_decreases_value():
    factor = AdjustmentFactor(name="injury_history", direction="down", magnitude_pct=0.05)
    result = apply_adjustments(100.0, [factor])
    assert result == pytest.approx(95.0)


def test_no_adjustments_returns_unchanged_value():
    assert apply_adjustments(100.0, []) == pytest.approx(100.0)


def test_multiple_adjustments_stack():
    factors = [
        AdjustmentFactor(name="squad_need", direction="up", magnitude_pct=0.04),
        AdjustmentFactor(name="contract_length_remaining", direction="down", magnitude_pct=0.02),
    ]
    result = apply_adjustments(100.0, factors)
    assert result == pytest.approx(102.0)


def test_exactly_five_factors_succeeds():
    factors = [
        AdjustmentFactor(name=name, direction="up", magnitude_pct=0.01)
        for name in [
            "injury_history",
            "contract_length_remaining",
            "sell_on_clause",
            "squad_need",
            "release_clause",
        ]
    ]
    apply_adjustments(100.0, factors)  # exactly 5 must succeed


def test_more_than_five_factors_raises():
    factors = [
        AdjustmentFactor(name=name, direction="up", magnitude_pct=0.01)
        for name in [
            "injury_history",
            "contract_length_remaining",
            "sell_on_clause",
            "squad_need",
            "release_clause",
        ]
    ]
    # The count check fires before the duplicate check (cheaper check first), so a
    # 6-item list — even one built by duplicating an existing factor — raises on
    # count, not on the duplicate.
    with pytest.raises(ValueError, match="at most 5 adjustment factors allowed"):
        apply_adjustments(100.0, factors + [factors[0]])


def test_duplicate_factor_name_raises():
    factors = [
        AdjustmentFactor(name="squad_need", direction="up", magnitude_pct=0.02),
        AdjustmentFactor(name="squad_need", direction="down", magnitude_pct=0.01),
    ]
    with pytest.raises(ValueError, match="duplicate adjustment factor"):
        apply_adjustments(100.0, factors)


def test_unknown_factor_name_raises():
    with pytest.raises(ValueError, match="unknown adjustment factor"):
        AdjustmentFactor(name="fan_sentiment", direction="up", magnitude_pct=0.05)


def test_invalid_direction_raises():
    with pytest.raises(ValueError, match="direction must be"):
        AdjustmentFactor(name="squad_need", direction="sideways", magnitude_pct=0.05)


def test_magnitude_over_cap_raises():
    with pytest.raises(ValueError, match="magnitude_pct must be"):
        AdjustmentFactor(name="squad_need", direction="up", magnitude_pct=0.06)


def test_zero_magnitude_raises():
    with pytest.raises(ValueError, match="magnitude_pct must be"):
        AdjustmentFactor(name="squad_need", direction="up", magnitude_pct=0.0)
