---
name: statistical-power
description: "Statistical power analysis and sample size estimation for experimental design. Use for computing required sample sizes for target power (1-beta), finding minimum detectable effect sizes (MDES), evaluating prospective or sensitivity power, and running simulation-based power analysis for complex or non-standard experimental designs."
disable-model-invocation: true
---

# Statistical Power & Sample Size Estimation

Prospective experimental design framework for calculating required sample sizes, minimum detectable effect sizes (MDES), and simulation-based power curves ($1 - \beta \ge 0.80$, $\alpha = 0.05$).

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Prospective, Never Retrospective Post-Hoc**: Run power analysis *before* data collection. Retrospective post-hoc power calculated from observed $p$-values is mathematically circular and invalid.
2. **Standard Power Baseline**: Target $\text{Power} (1 - \beta) = 0.80$ at $\alpha = 0.05$ (two-tailed) as default; target $1 - \beta = 0.90$ for high-cost confirmatory trials.
3. **Simulation for Complex Designs**: For hierarchical, clustered, zero-inflated, or unbalanced designs where closed-form analytical formulas break down, use Monte Carlo simulation power (`simulate_power.py`).
4. **Attrition & Drop-Out Buffer**: Always inflate calculated sample size by anticipated participant or data drop-out rate: $N_{\text{adjusted}} = N / (1 - \text{attrition})$.

---

## Bundled Helper Modules (`scripts/`, run from this skill's directory)

`power.py` and `simulate_power.py` are importable Python modules (`sample_size`, `power`, `mde`, `power_curve`, `simulate_power`, `find_sample_size`); running either script directly executes its built-in smoke tests and worked examples:

| Analysis Task | Invocation | Action |
|---|---|---|
| **Analytical Sample Size & MDE** | `python3 scripts/power.py` | Runs built-in smoke tests for t-test, ANOVA, proportions, correlation, and MDE |
| **Simulation-Based Power** | `python3 scripts/simulate_power.py` | Runs worked Monte Carlo examples (two-group, logistic, linear mixed) |

---

## Reference Guides

- [`references/closed_form_recipes.md`](references/closed_form_recipes.md) — Standard recipes for t-tests, ANOVA, linear regression, proportions, and chi-square tests.
- [`references/effect_sizes.md`](references/effect_sizes.md) — Cohen's benchmarks (small, medium, large), conversions between $d$, $r$, $\eta^2$, and odds ratios.
- [`references/simulation_based_power.md`](references/simulation_based_power.md) — Monte Carlo power analysis protocol for generalized linear mixed models (GLMMs) and non-normal residuals.

---

## Vault Integration

Downstream study power calculations, sample size justifications, and experimental parameters feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
