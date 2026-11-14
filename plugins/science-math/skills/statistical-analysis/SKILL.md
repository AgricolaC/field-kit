---
name: statistical-analysis
description: "Statistical testing, hypothesis evaluation, regression diagnostics, and effect size estimation. Use for selecting appropriate statistical tests (parametric vs non-parametric), verifying assumptions (normality, homoscedasticity, independence), computing effect sizes with confidence intervals, adjusting for multiple testing (FDR, Bonferroni), and generating publication-ready statistical summaries."
disable-model-invocation: true
---

# Statistical Analysis

Statistical testing and hypothesis evaluation framework ensuring proper test selection, rigorous assumption validation, effect size quantification, and false discovery rate (FDR) control.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Assumption Verification Gate**:
   - Never run parametric tests (t-test, ANOVA) without validating assumptions (Shapiro-Wilk for normality, Levene's test for homoscedasticity).
   - If normality fails ($p < 0.05$) or data is ordinal, switch to non-parametric equivalents (Mann-Whitney U, Wilcoxon signed-rank, Kruskal-Wallis).
2. **Never Report Lone P-Values**: Every statistical test report must state:
   - Test statistic with degrees of freedom (e.g. $t(48) = 2.45$).
   - Exact $p$-value (never $p < 0.05$ or $p = 0.000$).
   - Effect size with 95% confidence interval (Cohen's $d$, Hedges' $g$, $\eta^2$).
3. **Multiple Testing Correction**: When conducting $\ge 3$ comparisons, adjust $p$-values using Benjamini-Hochberg (FDR) or Holm-Bonferroni via `statsmodels.stats.multitest.multipletests`.
4. **Distinguish Significance from Practical Relevance**: High statistical power can make trivial effect sizes significant. Base scientific conclusions on effect size confidence intervals.

---

## Bundled CLI Tool Suite (`scripts/`)

- `scripts/assumption_checks.py`: Automates normality, equal variance, and outlier screening on CSV tabular data, recommending appropriate parametric or non-parametric test pathways.

---

## Decision Matrix for Common Tests

| Research Question | Data Type | Parametric Test | Non-Parametric Alternative |
|---|---|---|---|
| **2 Independent Groups** | Continuous | Independent samples t-test | Mann-Whitney U test |
| **2 Paired Groups** | Continuous | Paired samples t-test | Wilcoxon signed-rank test |
| **$\ge 3$ Independent Groups** | Continuous | One-way ANOVA | Kruskal-Wallis test |
| **$\ge 3$ Repeated Measures** | Continuous | Repeated-measures ANOVA | Friedman test |
| **Association / Correlation** | Continuous | Pearson's $r$ | Spearman's $\rho$ or Kendall's $\tau$ |
| **Contingency / Proportions** | Categorical | Chi-square test ($\chi^2$) | Fisher's exact test (small cells) |

---

## Reference Guides

- [`references/test_selection_guide.md`](references/test_selection_guide.md) — Comprehensive decision flowchart for parametric, non-parametric, and GLM tests.
- [`references/assumptions_and_diagnostics.md`](references/assumptions_and_diagnostics.md) — Checking normality, homoscedasticity, multicollinearity, leverage points.
- [`references/effect_sizes_and_power.md`](references/effect_sizes_and_power.md) — Formulas and interpretations for Cohen's d, Hedges' g, odds ratios, partial $\eta^2$.
- [`references/bayesian_statistics.md`](references/bayesian_statistics.md) — Bayes factors, credible intervals, and Bayesian t-tests.
- [`references/reporting_standards.md`](references/reporting_standards.md) — APA and AMA statistical reporting conventions.

---

## Vault Integration

Downstream statistical findings, effect size ledgers, and test registries feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
