# Statistical Analysis & Diagnostics Lens

Test selection, assumption checking, effect size estimation with confidence intervals, multiple-testing control, and Bayesian alternatives.

## Operating Rules

1. **Assumption Verification Gate**: Check normality (Shapiro-Wilk + Q-Q inspection) and homoscedasticity (Levene's test) before parametric tests. Switch to Welch's correction or non-parametric equivalents when assumptions fail.
2. **Complete Reporting (Never Lone $p$-Values)**: Always report test statistic + degrees of freedom, exact $p$-value (never `p = 0.000`), and effect size with 95% confidence interval (Cohen's $d$, Hedges' $g$, $\eta^2$, odds ratio).
3. **Multiple Testing Control**: For $\ge 3$ comparisons, adjust $p$-values with Benjamini-Hochberg (FDR) or Holm-Bonferroni (`statsmodels.stats.multitest.multipletests`).
4. **Statistical vs. Practical Significance**: Judge scientific relevance from effect-size confidence intervals, not $p < 0.05$ alone.

## Test Selection Matrix

| Research Question | Data Type | Parametric | Non-Parametric |
|---|---|---|---|
| 2 Independent Groups | Continuous | Independent t-test (Welch default) | Mann-Whitney U |
| 2 Paired Groups | Continuous | Paired t-test | Wilcoxon signed-rank |
| $\ge 3$ Independent Groups | Continuous | One-way ANOVA | Kruskal-Wallis |
| $\ge 3$ Repeated Measures | Continuous | Repeated-measures ANOVA / LMM | Friedman |
| Association | Continuous | Pearson $r$ | Spearman $\rho$ / Kendall $\tau$ |
| Contingency / Proportions | Categorical | Chi-square ($\chi^2$) | Fisher's exact |

## Verified Script (`../scripts/`)

Requires optional `numpy`, `pandas`, `scipy`, `matplotlib`, `seaborn`.

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/assumption_checks.py" data.csv --value-col score --group-col group --alpha 0.05
```

## Sub-References

- [`statistical-analysis/test_selection_guide.md`](statistical-analysis/test_selection_guide.md) — Decision flowchart for parametric, non-parametric, and GLM tests.
- [`statistical-analysis/assumptions_and_diagnostics.md`](statistical-analysis/assumptions_and_diagnostics.md) — Normality, homoscedasticity, multicollinearity, and leverage diagnostics.
- [`statistical-analysis/effect_sizes_and_power.md`](statistical-analysis/effect_sizes_and_power.md) — Formulas and CIs for Cohen's $d$, Hedges' $g$, $\eta^2$, and odds ratios.
- [`statistical-analysis/bayesian_statistics.md`](statistical-analysis/bayesian_statistics.md) — Bayes factors, credible intervals, and PyMC/ArviZ workflows.
- [`statistical-analysis/reporting_standards.md`](statistical-analysis/reporting_standards.md) — APA and AMA statistical reporting standards.
