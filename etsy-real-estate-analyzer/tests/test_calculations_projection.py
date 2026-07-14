import numpy_financial as npf
import pytest

from rental_analyzer.calculations import irr_npv, project_cash_flows

PURCHASE_PRICE = 200_000.0
DOWN_PAYMENT_PCT = 0.20
LOAN_AMOUNT = PURCHASE_PRICE * (1 - DOWN_PAYMENT_PCT)
ANNUAL_RATE = 0.06
LOAN_TERM_YEARS = 30
MONTHLY_RENT = 1_800.0
VACANCY_RATE = 0.05
MONTHLY_OPEX = 500.0
HOLDING_PERIOD_YEARS = 10
RENT_GROWTH = 0.02
EXPENSE_GROWTH = 0.02
EXIT_CAP_RATE = 0.065
DISCOUNT_RATE = 0.08


def test_project_cash_flows_year_one_matches_year_zero_noi_minus_debt_service():
    cash_flows = project_cash_flows(
        purchase_price=PURCHASE_PRICE,
        down_payment_pct=DOWN_PAYMENT_PCT,
        annual_rate=ANNUAL_RATE,
        loan_term_years=LOAN_TERM_YEARS,
        monthly_rent=MONTHLY_RENT,
        vacancy_rate=VACANCY_RATE,
        monthly_operating_expenses=MONTHLY_OPEX,
        holding_period_years=HOLDING_PERIOD_YEARS,
        rent_growth=RENT_GROWTH,
        expense_growth=EXPENSE_GROWTH,
        exit_cap_rate=EXIT_CAP_RATE,
    )
    # cash_flows[0] is the initial cash outlay (negative down payment); cash_flows[1]
    # is year 1's operating cash flow, before any growth has compounded.
    assert cash_flows[0] == pytest.approx(-PURCHASE_PRICE * DOWN_PAYMENT_PCT, abs=0.01)
    assert cash_flows[1] == pytest.approx(3_008.44, abs=1.0)  # 14,520 NOI - 11,511.56 debt service


def test_project_cash_flows_length_matches_holding_period_plus_initial_outlay():
    cash_flows = project_cash_flows(
        purchase_price=PURCHASE_PRICE,
        down_payment_pct=DOWN_PAYMENT_PCT,
        annual_rate=ANNUAL_RATE,
        loan_term_years=LOAN_TERM_YEARS,
        monthly_rent=MONTHLY_RENT,
        vacancy_rate=VACANCY_RATE,
        monthly_operating_expenses=MONTHLY_OPEX,
        holding_period_years=HOLDING_PERIOD_YEARS,
        rent_growth=RENT_GROWTH,
        expense_growth=EXPENSE_GROWTH,
        exit_cap_rate=EXIT_CAP_RATE,
    )
    # index 0 = initial outlay, indices 1..10 = ten years of operating cash flow,
    # with the final year including the terminal sale proceeds.
    assert len(cash_flows) == HOLDING_PERIOD_YEARS + 1


def test_final_year_includes_terminal_sale_value():
    cash_flows = project_cash_flows(
        purchase_price=PURCHASE_PRICE,
        down_payment_pct=DOWN_PAYMENT_PCT,
        annual_rate=ANNUAL_RATE,
        loan_term_years=LOAN_TERM_YEARS,
        monthly_rent=MONTHLY_RENT,
        vacancy_rate=VACANCY_RATE,
        monthly_operating_expenses=MONTHLY_OPEX,
        holding_period_years=HOLDING_PERIOD_YEARS,
        rent_growth=RENT_GROWTH,
        expense_growth=EXPENSE_GROWTH,
        exit_cap_rate=EXIT_CAP_RATE,
    )
    # The final year's cash flow must be much larger than a typical mid-holding
    # year's operating cash flow, because it includes the terminal sale.
    assert cash_flows[-1] > cash_flows[5] * 5


def test_irr_npv_matches_numpy_financial_oracle():
    # A short, simple, independently-checkable cash flow series rather than the
    # full 10-year projection — keeps this test's expected values easy to verify.
    simple_flows = [-40_000.0, 5_000.0, 6_000.0, 60_000.0]
    expected_irr = npf.irr(simple_flows)
    expected_npv = npf.npv(DISCOUNT_RATE, simple_flows)

    result_irr, result_npv = irr_npv(simple_flows, discount_rate=DISCOUNT_RATE)

    assert result_irr == pytest.approx(expected_irr, rel=1e-9)
    assert result_npv == pytest.approx(expected_npv, rel=1e-9)
