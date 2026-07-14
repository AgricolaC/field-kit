"""Pure-Python reference implementation of the analyzer's core calculations.

This module has no Excel/openpyxl dependency on purpose: it is the independently
unit-tested "oracle" that Task 5's Excel formulas are checked against, via the
`formulas` library evaluating the built workbook for the same fixed scenario.
"""
from __future__ import annotations

import numpy_financial as npf


def noi(*, monthly_rent: float, vacancy_rate: float, monthly_operating_expenses: float) -> float:
    """Annual Net Operating Income for a long-term rental."""
    gross_annual_rent = monthly_rent * 12
    effective_gross_income = gross_annual_rent * (1 - vacancy_rate)
    annual_opex = monthly_operating_expenses * 12
    return effective_gross_income - annual_opex


def cap_rate(*, annual_noi: float, purchase_price: float) -> float:
    return annual_noi / purchase_price


def mortgage_payment(*, loan_amount: float, annual_rate: float, term_years: int) -> float:
    """Standard fixed-rate monthly amortization payment."""
    r = annual_rate / 12
    n = term_years * 12
    if r == 0:
        return loan_amount / n
    return loan_amount * (r * (1 + r) ** n) / ((1 + r) ** n - 1)


def dscr(*, annual_noi: float, annual_debt_service: float) -> float:
    return annual_noi / annual_debt_service


def cash_on_cash(*, annual_noi: float, annual_debt_service: float, cash_invested: float) -> float:
    annual_pretax_cash_flow = annual_noi - annual_debt_service
    return annual_pretax_cash_flow / cash_invested


def project_cash_flows(
    *,
    purchase_price: float,
    down_payment_pct: float,
    annual_rate: float,
    loan_term_years: int,
    monthly_rent: float,
    vacancy_rate: float,
    monthly_operating_expenses: float,
    holding_period_years: int,
    rent_growth: float,
    expense_growth: float,
    exit_cap_rate: float,
) -> list[float]:
    """Returns [initial_outlay, year_1_cf, year_2_cf, ..., year_N_cf], where the
    final year's cash flow includes terminal sale proceeds net of the remaining
    loan balance."""
    down_payment = purchase_price * down_payment_pct
    loan_amount = purchase_price - down_payment
    monthly_payment = mortgage_payment(
        loan_amount=loan_amount, annual_rate=annual_rate, term_years=loan_term_years
    )
    annual_debt_service = monthly_payment * 12

    cash_flows = [-down_payment]
    current_rent = monthly_rent
    current_opex = monthly_operating_expenses
    for year in range(1, holding_period_years + 1):
        year_noi = noi(
            monthly_rent=current_rent,
            vacancy_rate=vacancy_rate,
            monthly_operating_expenses=current_opex,
        )
        year_cash_flow = year_noi - annual_debt_service

        if year == holding_period_years:
            remaining_balance = _remaining_loan_balance(
                loan_amount=loan_amount,
                annual_rate=annual_rate,
                term_years=loan_term_years,
                years_elapsed=holding_period_years,
            )
            terminal_sale_value = year_noi / exit_cap_rate
            year_cash_flow += terminal_sale_value - remaining_balance

        cash_flows.append(year_cash_flow)
        current_rent *= 1 + rent_growth
        current_opex *= 1 + expense_growth

    return cash_flows


def _remaining_loan_balance(
    *, loan_amount: float, annual_rate: float, term_years: int, years_elapsed: int
) -> float:
    """Outstanding principal on a fixed-rate amortizing loan after N years."""
    r = annual_rate / 12
    n = term_years * 12
    p = years_elapsed * 12
    if r == 0:
        return loan_amount * (1 - p / n)
    return loan_amount * ((1 + r) ** n - (1 + r) ** p) / ((1 + r) ** n - 1)


def irr_npv(cash_flows: list[float], *, discount_rate: float) -> tuple[float, float]:
    return float(npf.irr(cash_flows)), float(npf.npv(discount_rate, cash_flows))
