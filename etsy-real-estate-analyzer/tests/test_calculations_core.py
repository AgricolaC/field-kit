import pytest

from rental_analyzer.calculations import (
    cap_rate,
    cash_on_cash,
    dscr,
    mortgage_payment,
    noi,
)

# Fixed sample scenario (see plan's Global Constraints) — LTR property.
PURCHASE_PRICE = 200_000.0
DOWN_PAYMENT_PCT = 0.20
LOAN_AMOUNT = PURCHASE_PRICE * (1 - DOWN_PAYMENT_PCT)  # 160,000
ANNUAL_RATE = 0.06
LOAN_TERM_YEARS = 30
MONTHLY_RENT = 1_800.0
VACANCY_RATE = 0.05
MONTHLY_OPEX = 500.0


def test_noi_matches_hand_calculation():
    # Gross annual rent 21,600 * (1-0.05) = 20,520 EGI; minus 6,000 annual opex = 14,520
    result = noi(
        monthly_rent=MONTHLY_RENT,
        vacancy_rate=VACANCY_RATE,
        monthly_operating_expenses=MONTHLY_OPEX,
    )
    assert result == pytest.approx(14_520.0, abs=0.01)


def test_cap_rate_matches_hand_calculation():
    result = cap_rate(annual_noi=14_520.0, purchase_price=PURCHASE_PRICE)
    assert result == pytest.approx(0.0726, abs=0.0001)


def test_mortgage_payment_matches_standard_amortization_formula():
    # Independently computed here via the standard formula — not imported from
    # calculations.py — so this test can catch a bug in that implementation.
    r = ANNUAL_RATE / 12
    n = LOAN_TERM_YEARS * 12
    expected_monthly_payment = LOAN_AMOUNT * (r * (1 + r) ** n) / ((1 + r) ** n - 1)

    result = mortgage_payment(
        loan_amount=LOAN_AMOUNT, annual_rate=ANNUAL_RATE, term_years=LOAN_TERM_YEARS
    )
    assert result == pytest.approx(expected_monthly_payment, rel=1e-9)


def test_dscr_matches_hand_calculation():
    monthly_payment = mortgage_payment(
        loan_amount=LOAN_AMOUNT, annual_rate=ANNUAL_RATE, term_years=LOAN_TERM_YEARS
    )
    annual_debt_service = monthly_payment * 12
    result = dscr(annual_noi=14_520.0, annual_debt_service=annual_debt_service)
    expected = 14_520.0 / annual_debt_service
    assert result == pytest.approx(expected, rel=1e-9)


def test_cash_on_cash_matches_hand_calculation():
    monthly_payment = mortgage_payment(
        loan_amount=LOAN_AMOUNT, annual_rate=ANNUAL_RATE, term_years=LOAN_TERM_YEARS
    )
    annual_debt_service = monthly_payment * 12
    cash_invested = PURCHASE_PRICE * DOWN_PAYMENT_PCT  # 40,000, no closing costs modeled
    result = cash_on_cash(
        annual_noi=14_520.0,
        annual_debt_service=annual_debt_service,
        cash_invested=cash_invested,
    )
    expected = (14_520.0 - annual_debt_service) / cash_invested
    assert result == pytest.approx(expected, rel=1e-9)


def test_dscr_above_one_for_sample_scenario():
    # Sanity check the sample scenario is a "healthy" deal, not a red flag case —
    # if this ever fails, the sample scenario itself needs revisiting, not just the code.
    monthly_payment = mortgage_payment(
        loan_amount=LOAN_AMOUNT, annual_rate=ANNUAL_RATE, term_years=LOAN_TERM_YEARS
    )
    result = dscr(annual_noi=14_520.0, annual_debt_service=monthly_payment * 12)
    assert result > 1.0
