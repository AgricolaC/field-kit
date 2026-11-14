---
name: statsmodels
description: "Statistical modeling, econometrics, and hypothesis testing in Python using statsmodels. Use for OLS, GLM (logistic, Poisson, negative binomial), time series analysis (ARIMA, SARIMAX, VAR), discrete choice models, regression diagnostics, robust standard errors (HC0-HC3, HAC), and R-style formula interfaces."
disable-model-invocation: true
---

# Statsmodels

Statistical and econometric modeling framework providing rigorous parameter estimation, robust standard error estimators (HC0–HC3, Newey-West HAC), hypothesis testing (Wald, Likelihood Ratio), and R-style formula interfaces (`statsmodels.formula.api`).

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Formula API Precision**: Use `import statsmodels.formula.api as smf` for readable model declarations. Categorical factors must be marked explicitly with `C(factor)` and reference levels set explicitly (`C(treatment, Treatment(reference='Control'))`).
2. **Robust Standard Errors Selection**: Never rely on default OLS standard errors when heteroscedasticity or serial correlation is possible:
   - Heteroscedasticity: Use Huber-White robust errors (`cov_type='HC3'`).
   - Clustered data: Use cluster-robust standard errors (`cov_type='cluster', cov_kwds={'groups': groups}`).
   - Time series autocorrelation: Use Newey-West HAC standard errors (`cov_type='HAC', cov_kwds={'maxlags': lags}`).
3. **Count Data Overdispersion**: When modeling count outcomes, test Poisson against Negative Binomial. If variance significantly exceeds the mean ($\text{Var}(Y) \gg \mathbb{E}[Y]$), Poisson standard errors are severely anti-conservative.
4. **Time Series Stationarity**: Always test time series for unit roots (ADF test: `sm.tsa.stattools.adfuller`) before fitting ARIMA or VAR models.

---

## Quick Reference Pattern

```python
import statsmodels.formula.api as smf
import statsmodels.api as sm

# 1. Fit OLS with HC3 robust standard errors
ols_model = smf.ols("outcome ~ predictor + C(group)", data=df).fit(cov_type="HC3")
print(ols_model.summary())

# 2. Generalized Linear Model (GLM) for binary outcome
logit_model = smf.glm("success ~ age + dose", data=df, family=sm.families.Binomial()).fit()
odds_ratios = np.exp(logit_model.params)

# 3. Residual diagnostics
rainbow_test = sm.stats.diagnostic.linear_rainbow(ols_model) # linearity
bp_test = sm.stats.diagnostic.het_breuschpagan(ols_model.resid, ols_model.model.exog) # heteroscedasticity
```

---

## Reference Guides

- [`references/linear_models.md`](references/linear_models.md) — OLS, WLS, GLS, quantile regression, and robust linear models (RLM).
- [`references/glm.md`](references/glm.md) — Generalized Linear Models: Binomial, Poisson, Gamma, Negative Binomial.
- [`references/stats_diagnostics.md`](references/stats_diagnostics.md) — Breusch-Pagan, White, Durbin-Watson, Jarque-Bera, and VIF checks.
- [`references/time_series.md`](references/time_series.md) — ARIMA, SARIMAX, VAR, Granger causality, and state-space models.
- [`references/discrete_choice.md`](references/discrete_choice.md) — Logit, Probit, Multinomial Logit (MNLogit), and Poisson regression.
- [`references/model_selection.md`](references/model_selection.md) — AIC, BIC, likelihood ratio tests, and Wald tests.

---

## Vault Integration

Downstream regression tables, coefficient estimates, and econometric models feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
