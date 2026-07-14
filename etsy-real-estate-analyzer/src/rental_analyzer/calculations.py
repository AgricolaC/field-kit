"""Pure-Python reference implementation of the analyzer's core calculations.

This module has no Excel/openpyxl dependency on purpose: it is the independently
unit-tested "oracle" that Task 5's Excel formulas are checked against, via the
`formulas` library evaluating the built workbook for the same fixed scenario.
"""
from __future__ import annotations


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
