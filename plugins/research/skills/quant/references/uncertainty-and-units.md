# Uncertainty & Units Lens (SI / GUM Metrology)

Dimensional analysis (Pint), GUM uncertainty propagation (linearized & Monte Carlo), uncertainty budgeting, physical plausibility screening, static unit auditing, and JCGM 100:2008 result formatting.

## Operating Rules

1. **Explicit Dimensions**: Attach units via Pint `Quantity` objects rather than passing bare floats; audit Python sources with `audit_units.py` to catch stripped units and offset-temperature bugs.
2. **GUM Metrology (JCGM 100:2008)**: Separate Type A (statistical) and Type B (specification/calibration) components; validate linearized Taylor propagation against Monte Carlo sampling for nonlinear models.
3. **Significant Figures**: Quote uncertainty to at most 2 significant digits and round the nominal estimate to the same decimal place (`format_result.py`).
4. **Order-of-Magnitude Screening**: Check dimensionless groups, characteristic scales, and physical bounds (`check_plausibility.py`).

## Verified CLI Tool Suite (`../scripts/`)

All flags below match each script's `--help` output:

```bash
# 1. Unit conversion (with optional standard uncertainty & pint contexts)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/convert_units.py" --value 100 --unit "km/h" --to "m/s"

# 2. GUM linearized + Monte Carlo uncertainty propagation
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/propagate_uncertainty.py" \
  --expression "m*v**2/2" --variable "m=2.0,0.1" --variable "v=10.0,0.5" --unit "J"

# 3. GUM uncertainty budget table (--template prints an example JSON spec)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/uncertainty_budget.py" --spec budget.json --format markdown

# 4. Dimensionless groups, characteristic scales, and curated physical bands (--list shows names)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/check_plausibility.py" \
  --quantity "diameter=15 um" --band "eukaryotic_cell_diameter=diameter"

# 5. JCGM 100:2008 significant-figure formatting (styles: plusminus, ascii, parenthetic, scientific, latex)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/format_result.py" \
  --value 12.3456 --uncertainty 0.0789 --unit "m/s" --style latex --format text

# 6. Static Python source audit for unit/uncertainty hazards
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/audit_units.py" --input model.py --format markdown
```

## Sub-References

- [`uncertainty-and-units/gum-methodology.md`](uncertainty-and-units/gum-methodology.md) — JCGM 100:2008 GUM methodology and Monte Carlo validation.
- [`uncertainty-and-units/pint-recipes.md`](uncertainty-and-units/pint-recipes.md) — Pint `UnitRegistry`, custom units, NumPy arrays, and offset temperatures.
- [`uncertainty-and-units/uncertainties-recipes.md`](uncertainty-and-units/uncertainties-recipes.md) — `ufloat`, correlated inputs, and covariance matrices.
- [`uncertainty-and-units/reporting-rules.md`](uncertainty-and-units/reporting-rules.md) — Significant-digit rounding and LaTeX formatting rules.
- [`uncertainty-and-units/plausibility-scales.md`](uncertainty-and-units/plausibility-scales.md) — Characteristic scales and physical constants.
- [`uncertainty-and-units/domain-conversions.md`](uncertainty-and-units/domain-conversions.md) — Domain conversion factors (cgs, atomic, spectroscopy, molarity).
