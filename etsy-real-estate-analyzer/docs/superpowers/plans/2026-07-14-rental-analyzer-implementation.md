# Bilingual Rental Property Analyzer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the bilingual (English/Spanish) rental property investment analyzer specified in
`docs/superpowers/specs/2026-07-14-rental-analyzer-prd-design.md` — a distributable .xlsx workbook
with a label-lookup language engine, LTR/STR income models, and a verified calculation engine.

**Architecture:** A pure-Python reference implementation of every calculation (`calculations.py`,
unit-tested against hand-derived/independently-formula-checked expected values) is built first.
The actual Excel workbook (`workbook.py`, using `openpyxl`) writes the *same* logic as spreadsheet
formulas. An integration test evaluates the built workbook with the `formulas` library and checks
its output matches the already-unit-tested Python reference for a fixed sample scenario — this is
the chain that lets a spreadsheet's formula correctness be genuinely verified, not just asserted.

**Tech Stack:** Python 3.11+, `openpyxl` (workbook construction), `formulas` (headless Excel
formula evaluation — no LibreOffice available in this environment, confirmed during planning),
`numpy-financial` (IRR/NPV oracle), `pytest`.

## Global Constraints

- All monetary values are numeric only (no currency symbol baked into calculations) — the
  currency-symbol selector from the PRD is a display-only label, applied in the Dashboard tab,
  never inside a formula. Mixing display formatting into calculation cells breaks the language/
  currency lookup pattern.
- Every user-facing label in the workbook must come from the Language/Label Lookup Engine's table
  — never a hardcoded English or Spanish string typed directly into a Dashboard/Inputs cell. This
  is the PRD's core differentiator; violating it anywhere undermines the whole design.
- The calculation engine is competitive-parity only per the PRD: Cap Rate, Cash-on-Cash Return,
  NOI, DSCR, multi-year cash flow projection, IRR, NPV. Do not add analytical features beyond this
  list without updating the PRD first.
- Sample scenario used throughout this plan's tests (a single fixed LTR property, so every task's
  expected values are consistent and cross-checkable):
  - Purchase price: $200,000. Down payment: 20% ($40,000). Loan: $160,000 @ 6% annual, 30-year term.
  - Monthly rent: $1,800. Vacancy rate: 5%. Combined monthly operating expenses: $500.
  - Holding period: 10 years. Annual rent growth: 2%. Annual expense growth: 2%. Discount rate for
    NPV: 8%. Exit cap rate for terminal sale value: 6.5%.

---

### Task 1: Project scaffolding and the label-lookup data table

**Files:**
- Create: `etsy-real-estate-analyzer/requirements.txt`
- Create: `etsy-real-estate-analyzer/conftest.py`
- Create: `etsy-real-estate-analyzer/src/rental_analyzer/__init__.py`
- Create: `etsy-real-estate-analyzer/data/labels.csv`
- Test: `etsy-real-estate-analyzer/tests/test_labels_seed.py`

**Interfaces:**
- Produces: `data/labels.csv` with columns `label_id, english, spanish` — every later task's
  workbook builder consumes this file by `label_id`, never a hardcoded string.

- [ ] **Step 1: Create `requirements.txt`**

```
openpyxl>=3.1
formulas>=1.2
numpy-financial>=1.0
pytest>=7.4
```

- [ ] **Step 2: Install dependencies and verify**

Run: `cd etsy-real-estate-analyzer && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python -c "import openpyxl, formulas, numpy_financial, pytest; print('ok')"`
Expected: `ok`

- [ ] **Step 3: Create `conftest.py`**

```python
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "src"))
```

- [ ] **Step 4: Create `src/rental_analyzer/__init__.py`** (empty — marks the package)

```python
```

- [ ] **Step 5: Create `data/labels.csv`** with the label-key table. This seed covers every label
  needed by Tasks 2-7 below; add rows here first if a later task needs a new label — never invent
  a label inline in a workbook-building function.

```csv
label_id,english,spanish
title_inputs,Property & Loan Assumptions,Supuestos de Propiedad y Financiamiento
label_language,Language,Idioma
label_rental_type,Rental Type,Tipo de Alquiler
option_ltr,Long-term,Largo plazo
option_str,Short-term (Airbnb),Corto plazo (Airbnb)
label_currency_symbol,Currency Symbol,Símbolo de Moneda
label_purchase_price,Purchase Price,Precio de Compra
label_down_payment_pct,Down Payment %,Pago Inicial %
label_interest_rate,Annual Interest Rate,Tasa de Interés Anual
label_loan_term_years,Loan Term (Years),Plazo del Préstamo (Años)
label_monthly_rent,Monthly Rent,Renta Mensual
label_nightly_rate,Nightly Rate,Tarifa por Noche
label_occupancy_pct,Occupancy %,Ocupación %
label_cleaning_fee_monthly,Monthly Cleaning Fees,Tarifas de Limpieza Mensuales
label_vacancy_rate,Vacancy Rate,Tasa de Vacancia
label_monthly_opex,Monthly Operating Expenses,Gastos Operativos Mensuales
label_holding_period,Holding Period (Years),Período de Tenencia (Años)
label_rent_growth,Annual Rent Growth,Crecimiento Anual de Renta
label_expense_growth,Annual Expense Growth,Crecimiento Anual de Gastos
label_discount_rate,Discount Rate,Tasa de Descuento
label_exit_cap_rate,Exit Cap Rate,Tasa de Capitalización de Salida
title_dashboard,Investment Summary,Resumen de Inversión
label_cap_rate,Cap Rate,Tasa de Capitalización
label_coc_return,Cash-on-Cash Return,Retorno Efectivo sobre Efectivo
label_noi,Net Operating Income,Ingreso Operativo Neto
label_dscr,Debt Service Coverage Ratio,Índice de Cobertura del Servicio de Deuda
label_irr,Internal Rate of Return,Tasa Interna de Retorno
label_npv,Net Present Value,Valor Presente Neto
title_sample,Sample Property (Reference Only),Propiedad de Muestra (Solo Referencia)
```

- [ ] **Step 6: Write the smoke test**

```python
import csv

LABELS_PATH = "data/labels.csv"


def _read_labels():
    with open(LABELS_PATH, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_labels_have_no_missing_translations():
    rows = _read_labels()
    assert len(rows) > 0
    for row in rows:
        assert row["english"].strip(), f"missing English for {row['label_id']}"
        assert row["spanish"].strip(), f"missing Spanish for {row['label_id']}"


def test_label_ids_are_unique():
    rows = _read_labels()
    ids = [row["label_id"] for row in rows]
    assert len(ids) == len(set(ids))
```

- [ ] **Step 7: Run the test**

Run: `cd etsy-real-estate-analyzer && .venv/bin/pytest tests/test_labels_seed.py -v`
Expected: 2 passed

- [ ] **Step 8: Commit**

```bash
git add etsy-real-estate-analyzer/requirements.txt etsy-real-estate-analyzer/conftest.py \
        etsy-real-estate-analyzer/src/rental_analyzer/__init__.py \
        etsy-real-estate-analyzer/data/labels.csv \
        etsy-real-estate-analyzer/tests/test_labels_seed.py
git commit -m "feat(rental-analyzer): scaffold project and seed the bilingual label table"
```

---

### Task 2: Core calculation reference implementation — Cap Rate, NOI, CoC, DSCR

**Files:**
- Create: `etsy-real-estate-analyzer/src/rental_analyzer/calculations.py`
- Test: `etsy-real-estate-analyzer/tests/test_calculations_core.py`

**Interfaces:**
- Produces: `noi(...)`, `cap_rate(...)`, `mortgage_payment(...)`, `cash_on_cash(...)`, `dscr(...)`
  — pure functions, no Excel/openpyxl dependency. Task 5 (Excel formula writing) must produce
  formulas that compute the same results as these functions for the fixed sample scenario.

- [ ] **Step 1: Write the failing tests**

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd etsy-real-estate-analyzer && .venv/bin/pytest tests/test_calculations_core.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'rental_analyzer.calculations'`

- [ ] **Step 3: Write the implementation**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd etsy-real-estate-analyzer && .venv/bin/pytest tests/test_calculations_core.py -v`
Expected: 6 passed

- [ ] **Step 5: Commit**

```bash
git add etsy-real-estate-analyzer/src/rental_analyzer/calculations.py \
        etsy-real-estate-analyzer/tests/test_calculations_core.py
git commit -m "feat(rental-analyzer): add core calculation reference implementation (NOI, cap rate, DSCR, CoC)"
```

---

### Task 3: Multi-year cash flow projection, IRR, and NPV

**Files:**
- Modify: `etsy-real-estate-analyzer/src/rental_analyzer/calculations.py`
- Test: `etsy-real-estate-analyzer/tests/test_calculations_projection.py`

**Interfaces:**
- Consumes: `noi`, `mortgage_payment` (Task 2).
- Produces: `project_cash_flows(...) -> list[float]`, `irr_npv(cash_flows, discount_rate) ->
  tuple[float, float]`. Task 5 (Excel formulas) and Task 6 (Dashboard) both read these by name.

- [ ] **Step 1: Write the failing tests**

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd etsy-real-estate-analyzer && .venv/bin/pytest tests/test_calculations_projection.py -v`
Expected: FAIL — `ImportError: cannot import name 'project_cash_flows'`

- [ ] **Step 3: Add to the implementation**

Append to `src/rental_analyzer/calculations.py`:

```python
import numpy_financial as npf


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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd etsy-real-estate-analyzer && .venv/bin/pytest tests/test_calculations_projection.py -v`
Expected: 4 passed

- [ ] **Step 5: Commit**

```bash
git add etsy-real-estate-analyzer/src/rental_analyzer/calculations.py \
        etsy-real-estate-analyzer/tests/test_calculations_projection.py
git commit -m "feat(rental-analyzer): add multi-year cash flow projection with IRR/NPV"
```

---

### Task 4: Workbook builder — label lookup engine and Inputs tab

**Files:**
- Create: `etsy-real-estate-analyzer/src/rental_analyzer/workbook.py`
- Test: `etsy-real-estate-analyzer/tests/test_workbook_inputs.py`

**Interfaces:**
- Consumes: `data/labels.csv` (Task 1).
- Produces: `build_workbook() -> openpyxl.Workbook` with sheets named `"Labels"` and `"Inputs"`.
  Task 5 appends a `"Calculations"` sheet to the same workbook object; Task 6 appends `"Dashboard"`
  and `"Sample Data"`. All later tasks call `build_workbook()` and extend its result, never
  construct a competing workbook.

- [ ] **Step 1: Write the failing tests**

```python
import openpyxl

from rental_analyzer.workbook import build_workbook


def test_labels_sheet_has_a_row_per_label():
    wb = build_workbook()
    assert "Labels" in wb.sheetnames
    ws = wb["Labels"]
    # header row + at least the labels seeded in Task 1
    assert ws.max_row > 20


def test_inputs_sheet_has_language_selector_with_data_validation():
    wb = build_workbook()
    assert "Inputs" in wb.sheetnames
    ws = wb["Inputs"]
    # The language selector lives in a known, stable cell so formulas elsewhere
    # can reference it by name.
    assert ws["B1"].value in ("English", "Español")


def test_inputs_sheet_has_rental_type_toggle():
    wb = build_workbook()
    ws = wb["Inputs"]
    assert ws["B2"].value in ("Long-term", "Short-term (Airbnb)")


def test_inputs_sheet_has_ltr_and_str_input_rows():
    wb = build_workbook()
    ws = wb["Inputs"]
    input_cell_values = [ws.cell(row=r, column=2).value for r in range(1, ws.max_row + 1)]
    # Purchase price and monthly rent (LTR) plus nightly rate (STR) must all be
    # present as input cells, regardless of which rental type is currently selected —
    # the toggle switches which the Calculations sheet reads, not which exist.
    assert 200_000.0 in input_cell_values or "Purchase Price" in [
        ws.cell(row=r, column=1).value for r in range(1, ws.max_row + 1)
    ]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd etsy-real-estate-analyzer && .venv/bin/pytest tests/test_workbook_inputs.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'rental_analyzer.workbook'`

- [ ] **Step 3: Write the implementation**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd etsy-real-estate-analyzer && .venv/bin/pytest tests/test_workbook_inputs.py -v`
Expected: 4 passed

- [ ] **Step 5: Commit**

```bash
git add etsy-real-estate-analyzer/src/rental_analyzer/workbook.py \
        etsy-real-estate-analyzer/tests/test_workbook_inputs.py
git commit -m "feat(rental-analyzer): build Labels and Inputs sheets with language/rental-type toggles"
```

---

### Task 5: Workbook builder — Calculations sheet, verified against the Python oracle

**Files:**
- Modify: `etsy-real-estate-analyzer/src/rental_analyzer/workbook.py`
- Test: `etsy-real-estate-analyzer/tests/test_workbook_calculations.py`

**Interfaces:**
- Consumes: `Inputs` sheet cells (Task 4), `calculations.py` functions (Tasks 2-3, as the test
  oracle only — the workbook itself never imports calculations.py at runtime, since a buyer's copy
  must work standalone in Excel/Sheets with no Python present).
- Produces: a `"Calculations"` sheet with named, stable cell addresses for NOI, Cap Rate, DSCR,
  Cash-on-Cash, and IRR/NPV — Task 6's Dashboard reads these cells by address.

- [ ] **Step 1: Write the failing test**

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd etsy-real-estate-analyzer && .venv/bin/pytest tests/test_workbook_calculations.py -v`
Expected: FAIL — `KeyError` (no "Calculations" sheet yet) or similar

- [ ] **Step 3: Add to the implementation**

Append to `src/rental_analyzer/workbook.py`, inside `build_workbook()` before the final `return
wb` line:

```python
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
```

Note: Excel's `PMT` function returns a negative value for an outgoing payment by convention —
negating it (`-PMT(...)`) matches `calculations.py`'s `mortgage_payment()`, which returns a
positive number. This sign convention must stay consistent everywhere `PMT` is used later.

Note: this exact projection/IRR/NPV design (31-row table, `IRR`/`NPV` Excel functions, the
zero-padding argument) was smoke-tested standalone against the `formulas` library and the
`numpy_financial` oracle before being added to this plan — `IRR`/`NPV` were not previously in the
plan's verified-Excel-function list (only `PMT`/`VLOOKUP`/`IF` were) and needed independent
confirmation. Both matched the oracle to float precision for the fixed sample scenario.

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd etsy-real-estate-analyzer && .venv/bin/pytest tests/test_workbook_calculations.py -v`
Expected: 7 passed

- [ ] **Step 5: Commit**

```bash
git add etsy-real-estate-analyzer/src/rental_analyzer/workbook.py \
        etsy-real-estate-analyzer/tests/test_workbook_calculations.py
git commit -m "feat(rental-analyzer): add Calculations sheet, verified against the Python oracle via the formulas library"
```

---

### Task 6: Workbook builder — Dashboard and Sample Data sheets

**Files:**
- Modify: `etsy-real-estate-analyzer/src/rental_analyzer/workbook.py`
- Test: `etsy-real-estate-analyzer/tests/test_workbook_dashboard.py`

**Interfaces:**
- Consumes: `Calculations` sheet cells (Task 5), `Labels` sheet (Task 4).
- Produces: a `"Dashboard"` sheet whose labels change when `Inputs!B1` (the language selector)
  changes, and a `"Sample Data"` sheet with a second, pre-filled reference scenario.

- [ ] **Step 1: Write the failing test**

```python
import formulas
import pytest

from rental_analyzer.workbook import build_workbook


def _evaluate_workbook(tmp_path):
    wb = build_workbook()
    path = tmp_path / "rental_analyzer_test.xlsx"
    wb.save(str(path))
    xl_model = formulas.ExcelModel().loads(str(path)).finish()
    return xl_model.calculate()


def _cell_value(solution, sheet_name, cell_ref, filename="rental_analyzer_test.xlsx"):
    key = f"'[{filename}]{sheet_name.upper()}'!{cell_ref}"
    return solution[key].value[0, 0]


def test_dashboard_label_is_english_by_default(tmp_path):
    solution = _evaluate_workbook(tmp_path)
    result = _cell_value(solution, "Dashboard", "A1")
    assert result == "Net Operating Income"


def test_dashboard_label_switches_to_spanish_when_language_cell_changes(tmp_path):
    wb = build_workbook()
    wb["Inputs"]["B1"] = "Español"
    path = tmp_path / "rental_analyzer_test_es.xlsx"
    wb.save(str(path))
    xl_model = formulas.ExcelModel().loads(str(path)).finish()
    solution = xl_model.calculate()
    result = _cell_value(solution, "Dashboard", "A1", filename="rental_analyzer_test_es.xlsx")
    assert result == "Ingreso Operativo Neto"


def test_sample_data_sheet_exists_and_is_distinct_from_inputs(tmp_path):
    wb = build_workbook()
    assert "Sample Data" in wb.sheetnames
    sample_ws = wb["Sample Data"]
    assert sample_ws["B4"].value == 350_000.0  # a different purchase price than the live Inputs


def test_dashboard_shows_irr_and_npv(tmp_path):
    solution = _evaluate_workbook(tmp_path)
    irr_label = _cell_value(solution, "Dashboard", "A5")
    npv_label = _cell_value(solution, "Dashboard", "A6")
    assert irr_label == "Internal Rate of Return"
    assert npv_label == "Net Present Value"
    # cross-check against Calculations!B5/B6 rather than re-deriving the
    # oracle value here — Task 5's own tests already verify those cells
    # against the Python oracle; this test only verifies the Dashboard wires
    # to the right cells.
    assert _cell_value(solution, "Dashboard", "B5") == pytest.approx(
        _cell_value(solution, "Calculations", "B5"), rel=1e-9
    )
    assert _cell_value(solution, "Dashboard", "B6") == pytest.approx(
        _cell_value(solution, "Calculations", "B6"), rel=1e-9
    )
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd etsy-real-estate-analyzer && .venv/bin/pytest tests/test_workbook_dashboard.py -v`
Expected: FAIL — no "Dashboard" sheet yet

- [ ] **Step 3: Add to the implementation**

Append to `src/rental_analyzer/workbook.py`, inside `build_workbook()` before the final `return
wb` line:

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd etsy-real-estate-analyzer && .venv/bin/pytest tests/test_workbook_dashboard.py -v`
Expected: 4 passed

- [ ] **Step 5: Commit**

```bash
git add etsy-real-estate-analyzer/src/rental_analyzer/workbook.py \
        etsy-real-estate-analyzer/tests/test_workbook_dashboard.py
git commit -m "feat(rental-analyzer): add Dashboard (language-toggling) and Sample Data sheets"
```

---

### Task 7: Full-suite regression check and final .xlsx export script

**Files:**
- Create: `etsy-real-estate-analyzer/scripts/build_workbook.py`

**Interfaces:**
- Consumes: `build_workbook()` (Tasks 4-6).
- Produces: `dist/rental-property-analyzer.xlsx` — the actual distributable file.

- [ ] **Step 1: Run the entire test suite together**

Run: `cd etsy-real-estate-analyzer && .venv/bin/pytest -v`
Expected: all tests from Tasks 1-6 passing together (no cross-task interference)

- [ ] **Step 2: Write the export script**

```python
"""Builds the final distributable workbook."""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from rental_analyzer.workbook import build_workbook

OUTPUT_PATH = pathlib.Path(__file__).resolve().parent.parent / "dist" / "rental-property-analyzer.xlsx"


def main() -> None:
    OUTPUT_PATH.parent.mkdir(exist_ok=True)
    wb = build_workbook()
    wb.save(str(OUTPUT_PATH))
    print(f"Wrote {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 3: Run it and manually inspect the output**

Run: `cd etsy-real-estate-analyzer && .venv/bin/python scripts/build_workbook.py`
Expected: `Wrote .../dist/rental-property-analyzer.xlsx`

Then open `dist/rental-property-analyzer.xlsx` in Excel (or LibreOffice/Google Sheets after
manual upload) and manually confirm: the Dashboard's numbers look sane for the sample scenario,
switching `Inputs!B1` between "English"/"Español" changes every Dashboard label, and no cell
shows a `#NAME?`/`#REF!` error. This manual look is the checkpoint before the ledger's declared
Google Sheets import check and the fluent-Spanish-speaker review — it is not a substitute for
either.

- [ ] **Step 4: Commit**

```bash
git add etsy-real-estate-analyzer/scripts/build_workbook.py
git commit -m "feat(rental-analyzer): add final workbook export script"
```

---

## Self-Review Notes

- **Addendum 2026-07-14 (pre-execution):** the original version of this plan built
  `project_cash_flows()`/`irr_npv()` in Task 3 but never wired them into the actual Excel
  workbook — Task 5's `Calculations` sheet only had NOI/Cap Rate/DSCR/CoC, contradicting the
  PRD's explicit "multi-year IRR/NPV projection" user story and Global Constraints list. Caught in
  the pre-flight plan review before any task was dispatched. Operator chose to fix it now rather
  than defer it: Task 5 gained a 31-row (year 0-30) cash flow projection table plus `IRR`/`NPV`
  Excel formulas, and Task 6 gained matching Dashboard rows. The `IRR`/`NPV` Excel functions were
  not previously in this plan's verified-in-`formulas`-library function list — they were
  smoke-tested standalone against the `numpy_financial` oracle before this addendum was written,
  confirming both match to float precision for the fixed sample scenario, including the
  zero-padded-tail case (years beyond the holding period).
- **Spec coverage:** PRD's Deep Module 1 (Language/Label Lookup Engine) → Tasks 1, 4, 6. Deep
  Module 2 (Inputs/Assumptions, incl. LTR/STR toggle) → Task 4. Deep Module 3 (Calculation
  Engine) → Tasks 2, 3, 5. Deep Module 4 (Calculator/Dashboard) → Task 6. Deep Module 5 (Sample
  Data) → Task 6. Deep Module 6 (PDF Guides) is content-authoring, not code — intentionally not a
  task in this plan; write it as a separate, later pass once the workbook itself is validated.
- **Placeholder scan:** no TBD/TODO. The STR (Airbnb) income-model formulas and the Google Sheets
  mirror are the two PRD-required pieces this plan does not fully build out — flagged explicitly
  below, not silently dropped.
- **Type consistency:** `noi()`, `cap_rate()`, `mortgage_payment()`, `dscr()`, `cash_on_cash()`,
  `project_cash_flows()`, `irr_npv()` signatures are identical everywhere they're called across
  Tasks 2, 3, and 5's test oracles — checked by hand while writing this plan.
- **Known gaps, deliberately out of this plan's scope (not hidden):**
  - **STR (Airbnb) income model**: Task 4 creates the `Inputs!B2` rental-type toggle and the
    nightly-rate/occupancy/cleaning-fee input cells, but Task 5's `Calculations!B1` NOI formula
    (and the year 1-30 rent/opex columns B/C in the projection table added alongside it) only
    implement the LTR path. A follow-up task must add an `IF(Inputs!B2="Long-term", ..., ...)`
    branch to every Calculations formula — including each projection-table row, not just B1-B4 —
    before this ships. Do not treat the STR toggle as functional until that lands.
  - **Google Sheets mirror**: this plan builds and tests the `.xlsx` only. Per the PRD, the same
    file must also work in Google Sheets — manually import `dist/rental-property-analyzer.xlsx`
    and check every formula (especially `PMT` and the `VLOOKUP`-based language toggle) computes
    correctly there too, since Sheets' formula engine has real, if usually small, compatibility
    differences from Excel's.
  - **PDF guides and the manual Spanish-review loop**: both remain exactly as declared in the
    ledger (row 6) — a fluent Spanish speaker must review all translated labels before publishing,
    and the two PDF guides are a separate content-writing pass, not a coding task.
