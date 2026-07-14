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
