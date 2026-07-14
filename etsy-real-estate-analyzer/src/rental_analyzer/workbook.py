"""Builds the distributable workbook: Labels (language engine), Inputs, and later
sheets appended by Tasks 5-6."""
from __future__ import annotations

import csv
import pathlib

import openpyxl

LABELS_PATH = pathlib.Path(__file__).resolve().parent.parent.parent / "data" / "labels.csv"

# Sample scenario values (see plan Global Constraints) used as the workbook's
# default, pre-filled Inputs — matches calculations.py's test fixtures exactly,
# so Task 5's integration test can compare Excel output to the Python oracle.
DEFAULT_INPUTS = {
    "purchase_price": 200_000.0,
    "down_payment_pct": 0.20,
    "interest_rate": 0.06,
    "loan_term_years": 30,
    "monthly_rent": 1_800.0,
    "nightly_rate": 120.0,
    "occupancy_pct": 0.65,
    "cleaning_fee_monthly": 150.0,
    "vacancy_rate": 0.05,
    "monthly_opex": 500.0,
    "holding_period_years": 10,
    "rent_growth": 0.02,
    "expense_growth": 0.02,
    "discount_rate": 0.08,
    "exit_cap_rate": 0.065,
}


def _load_labels() -> list[dict[str, str]]:
    with open(LABELS_PATH, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _label(label_id: str, labels: list[dict[str, str]], language: str = "English") -> str:
    for row in labels:
        if row["label_id"] == label_id:
            return row["english"] if language == "English" else row["spanish"]
    raise KeyError(f"unknown label_id: {label_id!r}")


def build_workbook() -> openpyxl.Workbook:
    labels = _load_labels()
    wb = openpyxl.Workbook()

    labels_ws = wb.active
    labels_ws.title = "Labels"
    labels_ws.append(["label_id", "english", "spanish"])
    for row in labels:
        labels_ws.append([row["label_id"], row["english"], row["spanish"]])

    inputs_ws = wb.create_sheet("Inputs")
    inputs_ws["A1"] = _label("label_language", labels)
    inputs_ws["B1"] = "English"
    inputs_ws["A2"] = _label("label_rental_type", labels)
    inputs_ws["B2"] = "Long-term"
    inputs_ws["A3"] = _label("label_currency_symbol", labels)
    inputs_ws["B3"] = "$"
    inputs_ws["A4"] = _label("label_purchase_price", labels)
    inputs_ws["B4"] = DEFAULT_INPUTS["purchase_price"]
    inputs_ws["A5"] = _label("label_down_payment_pct", labels)
    inputs_ws["B5"] = DEFAULT_INPUTS["down_payment_pct"]
    inputs_ws["A6"] = _label("label_interest_rate", labels)
    inputs_ws["B6"] = DEFAULT_INPUTS["interest_rate"]
    inputs_ws["A7"] = _label("label_loan_term_years", labels)
    inputs_ws["B7"] = DEFAULT_INPUTS["loan_term_years"]
    inputs_ws["A8"] = _label("label_monthly_rent", labels)
    inputs_ws["B8"] = DEFAULT_INPUTS["monthly_rent"]
    inputs_ws["A9"] = _label("label_nightly_rate", labels)
    inputs_ws["B9"] = DEFAULT_INPUTS["nightly_rate"]
    inputs_ws["A10"] = _label("label_occupancy_pct", labels)
    inputs_ws["B10"] = DEFAULT_INPUTS["occupancy_pct"]
    inputs_ws["A11"] = _label("label_cleaning_fee_monthly", labels)
    inputs_ws["B11"] = DEFAULT_INPUTS["cleaning_fee_monthly"]
    inputs_ws["A12"] = _label("label_vacancy_rate", labels)
    inputs_ws["B12"] = DEFAULT_INPUTS["vacancy_rate"]
    inputs_ws["A13"] = _label("label_monthly_opex", labels)
    inputs_ws["B13"] = DEFAULT_INPUTS["monthly_opex"]
    inputs_ws["A14"] = _label("label_holding_period", labels)
    inputs_ws["B14"] = DEFAULT_INPUTS["holding_period_years"]
    inputs_ws["A15"] = _label("label_rent_growth", labels)
    inputs_ws["B15"] = DEFAULT_INPUTS["rent_growth"]
    inputs_ws["A16"] = _label("label_expense_growth", labels)
    inputs_ws["B16"] = DEFAULT_INPUTS["expense_growth"]
    inputs_ws["A17"] = _label("label_discount_rate", labels)
    inputs_ws["B17"] = DEFAULT_INPUTS["discount_rate"]
    inputs_ws["A18"] = _label("label_exit_cap_rate", labels)
    inputs_ws["B18"] = DEFAULT_INPUTS["exit_cap_rate"]

    dv = openpyxl.worksheet.datavalidation.DataValidation(
        type="list", formula1='"English,Español"', allow_blank=False
    )
    inputs_ws.add_data_validation(dv)
    dv.add(inputs_ws["B1"])

    rental_type_dv = openpyxl.worksheet.datavalidation.DataValidation(
        type="list", formula1='"Long-term,Short-term (Airbnb)"', allow_blank=False
    )
    inputs_ws.add_data_validation(rental_type_dv)
    rental_type_dv.add(inputs_ws["B2"])

    calc_ws = wb.create_sheet("Calculations")
    calc_ws["A1"] = _label("label_noi", labels)
    calc_ws["B1"] = (
        "=(Inputs!B8*12*(1-Inputs!B12))-(Inputs!B13*12)"
    )
    calc_ws["A2"] = _label("label_cap_rate", labels)
    calc_ws["B2"] = "=B1/Inputs!B4"
    calc_ws["A3"] = _label("label_dscr", labels)
    calc_ws["B3"] = (
        "=B1/(-PMT(Inputs!B6/12,Inputs!B7*12,Inputs!B4*(1-Inputs!B5))*12)"
    )
    calc_ws["A4"] = _label("label_coc_return", labels)
    calc_ws["B4"] = (
        "=(B1-(-PMT(Inputs!B6/12,Inputs!B7*12,Inputs!B4*(1-Inputs!B5))*12))"
        "/(Inputs!B4*Inputs!B5)"
    )
    calc_ws["A5"] = _label("label_irr", labels)
    calc_ws["A6"] = _label("label_npv", labels)

    # Multi-year cash flow projection table backing IRR/NPV (B5/B6 below). Year
    # 0 is the initial cash outlay; years 1-30 are annual operating cash flow
    # with compounding rent/expense growth. The terminal sale value and the
    # remaining loan payoff are injected only into the row matching the
    # selected holding period (Inputs!B14) — every other row's cash flow (H)
    # is forced to 0 via the IF(A<=Inputs!$B$14, ...) guard, which is
    # mathematically inert for IRR/NPV (verified: zero-padding a cash flow
    # series does not change its IRR or NPV root). 30 years is a fixed cap
    # matching the default max loan term; a holding period beyond 30 years is
    # out of scope (YAGNI, matches the PRD's competitive-parity-only
    # calculation engine) and is not guarded against.
    MAX_PROJECTION_YEARS = 30
    calc_ws["A8"] = "Year"
    calc_ws["B8"] = "Annual Rent"
    calc_ws["C8"] = "Annual Opex"
    calc_ws["D8"] = "NOI"
    calc_ws["E8"] = "Debt Service"
    calc_ws["F8"] = "Terminal Sale Value"
    calc_ws["G8"] = "Remaining Loan Balance"
    calc_ws["H8"] = "Cash Flow"

    first_year_row = 9
    calc_ws.cell(row=first_year_row, column=1, value=0)
    calc_ws.cell(row=first_year_row, column=8, value="=-Inputs!B4*Inputs!B5")

    for offset in range(1, MAX_PROJECTION_YEARS + 1):
        row = first_year_row + offset
        prev_row = row - 1
        calc_ws.cell(row=row, column=1, value=f"=A{prev_row}+1")
        if offset == 1:
            calc_ws.cell(row=row, column=2, value="=Inputs!B8*12")
            calc_ws.cell(row=row, column=3, value="=Inputs!B13*12")
        else:
            calc_ws.cell(row=row, column=2, value=f"=B{prev_row}*(1+Inputs!$B$15)")
            calc_ws.cell(row=row, column=3, value=f"=C{prev_row}*(1+Inputs!$B$16)")
        calc_ws.cell(row=row, column=4, value=f"=B{row}*(1-Inputs!$B$12)-C{row}")
        calc_ws.cell(
            row=row,
            column=5,
            value=(
                f"=IF(A{row}<=Inputs!$B$7,"
                "(-PMT(Inputs!$B$6/12,Inputs!$B$7*12,Inputs!$B$4*(1-Inputs!$B$5)))*12,0)"
            ),
        )
        calc_ws.cell(
            row=row, column=6, value=f"=IF(A{row}=Inputs!$B$14,D{row}/Inputs!$B$18,0)"
        )
        calc_ws.cell(
            row=row,
            column=7,
            value=(
                f"=IF(A{row}=Inputs!$B$14,"
                "Inputs!$B$4*(1-Inputs!$B$5)*"
                "(((1+Inputs!$B$6/12)^(Inputs!$B$7*12)-(1+Inputs!$B$6/12)^(A"
                f"{row}*12))/((1+Inputs!$B$6/12)^(Inputs!$B$7*12)-1)),0)"
            ),
        )
        calc_ws.cell(
            row=row,
            column=8,
            value=f"=IF(A{row}<=Inputs!$B$14,D{row}-E{row}+F{row}-G{row},0)",
        )

    last_row = first_year_row + MAX_PROJECTION_YEARS
    calc_ws["B5"] = f"=IRR(H{first_year_row}:H{last_row})"
    calc_ws["B6"] = f"=H{first_year_row}+NPV(Inputs!$B$17,H{first_year_row + 1}:H{last_row})"

    dashboard_ws = wb.create_sheet("Dashboard")
    # Each label looks up the English/Spanish column based on Inputs!B1, via a
    # 2-column lookup on the Labels sheet — this is the language-toggle mechanism
    # every user-facing sheet must use.
    dashboard_ws["A1"] = (
        '=IF(Inputs!B1="English",'
        'VLOOKUP("label_noi",Labels!A:C,2,FALSE),'
        'VLOOKUP("label_noi",Labels!A:C,3,FALSE))'
    )
    dashboard_ws["B1"] = "=Calculations!B1"
    dashboard_ws["A2"] = (
        '=IF(Inputs!B1="English",'
        'VLOOKUP("label_cap_rate",Labels!A:C,2,FALSE),'
        'VLOOKUP("label_cap_rate",Labels!A:C,3,FALSE))'
    )
    dashboard_ws["B2"] = "=Calculations!B2"
    dashboard_ws["A3"] = (
        '=IF(Inputs!B1="English",'
        'VLOOKUP("label_dscr",Labels!A:C,2,FALSE),'
        'VLOOKUP("label_dscr",Labels!A:C,3,FALSE))'
    )
    dashboard_ws["B3"] = "=Calculations!B3"
    dashboard_ws["A4"] = (
        '=IF(Inputs!B1="English",'
        'VLOOKUP("label_coc_return",Labels!A:C,2,FALSE),'
        'VLOOKUP("label_coc_return",Labels!A:C,3,FALSE))'
    )
    dashboard_ws["B4"] = "=Calculations!B4"
    dashboard_ws["A5"] = (
        '=IF(Inputs!B1="English",'
        'VLOOKUP("label_irr",Labels!A:C,2,FALSE),'
        'VLOOKUP("label_irr",Labels!A:C,3,FALSE))'
    )
    dashboard_ws["B5"] = "=Calculations!B5"
    dashboard_ws["A6"] = (
        '=IF(Inputs!B1="English",'
        'VLOOKUP("label_npv",Labels!A:C,2,FALSE),'
        'VLOOKUP("label_npv",Labels!A:C,3,FALSE))'
    )
    dashboard_ws["B6"] = "=Calculations!B6"

    sample_ws = wb.create_sheet("Sample Data")
    sample_ws["A1"] = _label("title_sample", labels)
    sample_ws["A3"] = _label("label_currency_symbol", labels)
    sample_ws["B3"] = "$"
    sample_ws["A4"] = _label("label_purchase_price", labels)
    sample_ws["B4"] = 350_000.0
    sample_ws["A5"] = _label("label_monthly_rent", labels)
    sample_ws["B5"] = 2_600.0

    return wb
