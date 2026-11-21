---
name: quant
description: "Quantitative research hub: experimental design & DOE, prospective statistical power, hypothesis testing & assumption diagnostics, SI/GUM uncertainty & units, and redacted local EDA profiling."
disable-model-invocation: true
---

# quant

Unified quantitative rigor hub spanning study design, prospective power, redacted data profiling, statistical inference, and SI/GUM metrology.

---

## Shared Quantitative Invariants

1. **Contract before computation.** Fix estimand, unit of randomization/analysis, bounds, and missing-data rules before running calculations.
2. **Provenance output always.** Record script/package versions, RNG seeds, input bounds, sample sizes, and exact parameters.
3. **Fail visible, not plausible.** Never mask violated assumptions, underpowered designs, missing dependencies, or dimensional errors with approximations.
4. **No premature numerical certainty.** Profile empirical distributions with redacted local EDA before locking thresholds, transformations, or test families.
5. **Complete quantitative reporting.** Never report lone $p$-values or bare floats; pair every claim with effect sizes + CIs, units, and GUM-rounded uncertainties.

---

## Lens Dispatch Table

Load the matching lens in `references/` before executing a stage:

| Stage / Need | Lens Reference | Primary Scripts (`scripts/`) |
|---|---|---|
| **1. Study Design & DOE** (randomization, blocking, factorial/RSM) | [`references/experimental-design.md`](references/experimental-design.md) | `randomization.py`, `doe_designs.py` |
| **2. Prospective Power & MDES** (closed-form & Monte Carlo) | [`references/statistical-power.md`](references/statistical-power.md) | `power.py`, `simulate_power.py` |
| **3. Redacted Local EDA** (profiling, leakage, distribution sensitivity) | [`references/eda-redacted.md`](references/eda-redacted.md) | `tabular_profile.py`, `missingness_leakage_audit.py`, `distribution_sensitivity.py`, `eda_analyzer.py` |
| **4. Statistical Testing & Diagnostics** (assumptions, effect sizes, FDR, Bayes) | [`references/statistical-analysis.md`](references/statistical-analysis.md) | `assumption_checks.py` |
| **5. Units & GUM Uncertainty** (Pint, propagation, budgets, plausibility) | [`references/uncertainty-and-units.md`](references/uncertainty-and-units.md) | `convert_units.py`, `propagate_uncertainty.py`, `uncertainty_budget.py`, `check_plausibility.py`, `format_result.py`, `audit_units.py` |

---

## Verified CLI Quick Reference (`scripts/`)

Run any script with `--help` for complete options.

### Metrology, Units & GUM Uncertainty
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/convert_units.py" --value 100 --unit "km/h" --to "m/s"
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/propagate_uncertainty.py" --expression "m*v**2/2" --variable "m=2.0,0.1" --variable "v=10.0,0.5"
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/uncertainty_budget.py" --spec budget.json --format markdown
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/check_plausibility.py" --quantity "diameter=15 um" --band "eukaryotic_cell_diameter=diameter"
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/format_result.py" --value 12.3456 --uncertainty 0.0789 --style latex --format text
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/audit_units.py" --input model.py --format markdown
```

### Redacted Local EDA (stdlib-only, fail-closed)
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/tabular_profile.py" data.csv --root . --output profile.json
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/missingness_leakage_audit.py" data.csv --root . --entity-column subject_id --split-column split
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/distribution_sensitivity.py" data.csv --root . --column val --output sensitivity.json
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/eda_analyzer.py" data.csv --root . --format markdown --output eda_report.md
```

### Design, Power & Assumption Diagnostics (optional `numpy`/`pandas`/`scipy`/`statsmodels`/`pyDOE3`)
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/randomization.py" --method block --n 60 --arms treatment,control --seed 42 --output schedule.csv
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/doe_designs.py" --design two_level --factors '{"temp":[20,60],"conc":[1,10]}' --seed 42
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/power.py" --mode sample-size --test t_ind --effect-size 0.5 --power 0.80
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/simulate_power.py" --example two_group --n 64 --effect 0.5 --sims 1000
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/assumption_checks.py" data.csv --value-col score --group-col group
```

---

## Downstream Handoffs

- Publication figures & venue formatting: [`research:publish`](../publish/SKILL.md)
- Methodological critique & review: [`research:peer-review`](../peer-review/SKILL.md)
- Knowledge ingestion & synthesis: [`vault:ingest`](../../../vault/skills/ingest/SKILL.md), [`vault:learn`](../../../vault/skills/learn/SKILL.md)
