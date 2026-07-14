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

    return wb
