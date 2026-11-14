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

## Bundled CLI Tool Suite (`scripts/`)

| Analysis Task | Command | Action |
|---|---|---|
| **Analytical Sample Size** | `python3 scripts/power.py --test t_test_ind --effect-size 0.5 --power 0.8` | Computes required per-group $N$ for two-sample t-test |
| **Minimum Detectable Effect** | `python3 scripts/power.py --test anova --n 120 --k 3 --power 0.8` | Computes smallest detectable effect size ($f$) given fixed budget $N$ |
| **Simulation-Based Power** | `python3 scripts/simulate_power.py --model hierarchical --sims 1000` | Simulates empirical rejection rate across synthetic populations |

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
