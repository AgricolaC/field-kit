---
name: uncertainty-and-units
description: "Dimensional analysis, unit conversion, and uncertainty propagation for scientific computation. Use for Pint unit arithmetic, GUM uncertainty propagation (linear/Monte Carlo via uncertainties package), uncertainty budgets, order-of-magnitude plausibility screening, and SI-compliant result formatting."
disable-model-invocation: true
---

# Uncertainty and Units

Dimensional analysis and metrological framework enforcing SI unit consistency (Pint), GUM-compliant uncertainty propagation (linear and Monte Carlo via `uncertainties`), uncertainty budgeting, and order-of-magnitude plausibility checks.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Explicit Dimensions Over Raw Floats**: Never pass bare floats between scientific modules. Attach physical units via Pint `Quantity` objects; arithmetic automatically checks dimensional homogeneity.
2. **GUM Metrology Standards**:
   - Type A: Evaluated by statistical analysis of series of observations (sample standard error).
   - Type B: Evaluated by other means (calibration certificates, manufacturer tolerances, rectangular distributions).
   - Combined standard uncertainty $u_c(y)$ propagated via first-order Taylor series or Monte Carlo.
3. **Significant Figures Compliance**: The uncertainty determines the precision of the value. Quote uncertainty to at most 2 significant digits, and round the nominal value to match the least significant digit of the uncertainty (e.g. $10.42 \pm 0.15$, not $10.42371 \pm 0.1529$).
4. **Order-of-Magnitude Plausibility Filter**: Screen calculated results against physical boundary limits (e.g., speed $\le c$, temperature $\ge 0\text{ K}$, efficiency $\le 1.0$) using `check_plausibility.py`.

---

## Bundled CLI Tool Suite (`scripts/`; run from your project directory)

| Stage | Command | Action |
|---|---|---|
| **Unit Conversion** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/uncertainty-and-units/scripts/convert_units.py" --value 100 --unit "km/h" --to "m/s"` | Converts physical quantities with dimensional verification |
| **Propagate Uncertainty** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/uncertainty-and-units/scripts/propagate_uncertainty.py" --expression "m*v**2/2" --variable "m=2.0,0.1" --variable "v=10.0,0.5"` | Computes combined uncertainty using linear propagation or Monte Carlo |
| **Uncertainty Budget** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/uncertainty-and-units/scripts/uncertainty_budget.py" --spec budget.json` | Builds GUM uncertainty budget table showing component contributions |
| **Plausibility Check** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/uncertainty-and-units/scripts/check_plausibility.py" --quantity "diameter=12 um" --band eukaryotic_cell_diameter=diameter` | Audits result against physical scales, dimensionless groups, and curated bands |
| **Format Result** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/uncertainty-and-units/scripts/format_result.py" --value 12.3456 --uncertainty 0.0789 --format text --style latex` | Formats value and uncertainty to proper significant figures |

---

## Reference Guides

- [`references/gum-methodology.md`](references/gum-methodology.md) — Guide to the Expression of Uncertainty in Measurement (JCGM 100:2008).
- [`references/pint-recipes.md`](references/pint-recipes.md) — UnitRegistry, custom units, NumPy array integration, temperature conversions.
- [`references/uncertainties-recipes.md`](references/uncertainties-recipes.md) — ufloat objects, correlated variables, covariance matrices.
- [`references/reporting-rules.md`](references/reporting-rules.md) — Significant figures, rounding rules, LaTeX formatting ($a \pm b$).
- [`references/plausibility-scales.md`](references/plausibility-scales.md) — Physical scales and characteristic constants (atomic, biological, astrophysical).
- [`references/domain-conversions.md`](references/domain-conversions.md) — Non-standard legacy units (cgs, imperial, atomic units) and conversion factors.

---

## Vault Integration

Downstream metrology budgets, uncertainty intervals, and physical constants feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
