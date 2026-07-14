import formulas
import pytest

from rental_analyzer.calculations import (
    cap_rate,
    cash_on_cash,
    dscr,
    irr_npv,
    mortgage_payment,
    noi,
    project_cash_flows,
)
from rental_analyzer.workbook import build_workbook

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


def _evaluate_workbook(tmp_path):
    wb = build_workbook()
    path = tmp_path / "rental_analyzer_test.xlsx"
    wb.save(str(path))
    xl_model = formulas.ExcelModel().loads(str(path)).finish()
    return xl_model.calculate()


def _cell_value(solution, sheet_name, cell_ref, filename="rental_analyzer_test.xlsx"):
    key = f"'[{filename}]{sheet_name.upper()}'!{cell_ref}"
    return solution[key].value[0, 0]


def test_excel_noi_matches_python_oracle(tmp_path):
    solution = _evaluate_workbook(tmp_path)
    expected = noi(
        monthly_rent=MONTHLY_RENT,
        vacancy_rate=VACANCY_RATE,
        monthly_operating_expenses=MONTHLY_OPEX,
    )
    result = _cell_value(solution, "Calculations", "B1")
    assert result == pytest.approx(expected, rel=1e-6)


def test_excel_cap_rate_matches_python_oracle(tmp_path):
    solution = _evaluate_workbook(tmp_path)
    expected_noi = noi(
        monthly_rent=MONTHLY_RENT,
        vacancy_rate=VACANCY_RATE,
        monthly_operating_expenses=MONTHLY_OPEX,
    )
    expected = cap_rate(annual_noi=expected_noi, purchase_price=PURCHASE_PRICE)
    result = _cell_value(solution, "Calculations", "B2")
    assert result == pytest.approx(expected, rel=1e-6)


def test_excel_dscr_matches_python_oracle(tmp_path):
    solution = _evaluate_workbook(tmp_path)
    expected_noi = noi(
        monthly_rent=MONTHLY_RENT,
        vacancy_rate=VACANCY_RATE,
        monthly_operating_expenses=MONTHLY_OPEX,
    )
    expected_payment = mortgage_payment(
        loan_amount=LOAN_AMOUNT, annual_rate=ANNUAL_RATE, term_years=LOAN_TERM_YEARS
    )
    expected = dscr(annual_noi=expected_noi, annual_debt_service=expected_payment * 12)
    result = _cell_value(solution, "Calculations", "B3")
    assert result == pytest.approx(expected, rel=1e-6)


def test_excel_cash_on_cash_matches_python_oracle(tmp_path):
    solution = _evaluate_workbook(tmp_path)
    expected_noi = noi(
        monthly_rent=MONTHLY_RENT,
        vacancy_rate=VACANCY_RATE,
        monthly_operating_expenses=MONTHLY_OPEX,
    )
    expected_payment = mortgage_payment(
        loan_amount=LOAN_AMOUNT, annual_rate=ANNUAL_RATE, term_years=LOAN_TERM_YEARS
    )
    expected = cash_on_cash(
        annual_noi=expected_noi,
        annual_debt_service=expected_payment * 12,
        cash_invested=PURCHASE_PRICE * DOWN_PAYMENT_PCT,
    )
    result = _cell_value(solution, "Calculations", "B4")
    assert result == pytest.approx(expected, rel=1e-6)


def test_excel_irr_matches_python_oracle(tmp_path):
    solution = _evaluate_workbook(tmp_path)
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
    expected_irr, _ = irr_npv(cash_flows, discount_rate=DISCOUNT_RATE)
    result = _cell_value(solution, "Calculations", "B5")
    assert result == pytest.approx(expected_irr, rel=1e-5)


def test_excel_npv_matches_python_oracle(tmp_path):
    solution = _evaluate_workbook(tmp_path)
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
    _, expected_npv = irr_npv(cash_flows, discount_rate=DISCOUNT_RATE)
    result = _cell_value(solution, "Calculations", "B6")
    assert result == pytest.approx(expected_npv, rel=1e-4)


def test_excel_year_beyond_holding_period_has_zero_cash_flow(tmp_path):
    # Year 11 (row 20) is past the 10-year holding period in the default
    # Inputs — its cash flow must be zeroed out, not carry a phantom debt
    # service payment past the property's sale.
    solution = _evaluate_workbook(tmp_path)
    result = _cell_value(solution, "Calculations", "H20")
    assert result == pytest.approx(0.0, abs=0.01)
