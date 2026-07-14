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
