# Statistical Power & Sample Size Lens

Prospective sample-size estimation, achieved power, minimum detectable effect sizes (MDES), and Monte Carlo simulation power.

## Operating Rules

1. **Prospective Only**: Compute power *before* data collection. Post-hoc power calculated from an observed $p$-value is algebraically redundant and uninformative.
2. **Baseline Targets**: Use $1 - \beta = 0.80$, $\alpha = 0.05$ (two-tailed) as default; use $1 - \beta = 0.90$ for high-cost confirmatory studies.
3. **Simulation for Complex Topologies**: Use `scripts/simulate_power.py` when closed-form assumptions fail (mixed/hierarchical models, clustered trials, logistic/Poisson regression, non-normal outcomes, attrition).
4. **Attrition Buffer**: Inflate required sample size by expected drop-out: $N_{\text{adj}} = \lceil N / (1 - r_{\text{attrition}}) \rceil$.

## Verified Scripts (`../scripts/`)

Requires optional `statsmodels`, `scipy`, `numpy` (`pandas` for mixed-model simulations).

```bash
# Closed-form sample size (per group for t_ind / two_proportions; total for anova / correlation)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/power.py" --mode sample-size --test t_ind --effect-size 0.5 --power 0.80 --alpha 0.05

# Minimum detectable effect size (MDE) for a fixed sample budget
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/power.py" --mode mde --test anova --n 120 --k-groups 3 --power 0.80

# Achieved power for a planned n
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/power.py" --mode power --test t_ind --effect-size 0.5 --n 64

# Monte Carlo simulation power (built-in examples: two_group, logistic, cluster, mixed_repeated)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/simulate_power.py" --example two_group --n 64 --effect 0.5 --sims 1000 --seed 0
```

For custom data-generating processes, import `simulate_power` and `find_sample_size` from `scripts/simulate_power.py`.

## Sub-References

- [`statistical-power/closed_form_recipes.md`](statistical-power/closed_form_recipes.md) — Closed-form recipes for t-tests, ANOVA, regression, proportions, and chi-square.
- [`statistical-power/effect_sizes.md`](statistical-power/effect_sizes.md) — Effect size benchmarks and conversions across $d$, $r$, $\eta^2$, $f$, and odds ratios.
- [`statistical-power/simulation_based_power.md`](statistical-power/simulation_based_power.md) — Monte Carlo simulation protocol for GLMMs, clusters, and non-normal residuals.
