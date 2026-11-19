---
name: pymc
description: "Probabilistic programming and Bayesian modeling in Python using PyMC. Use for Bayesian parameter estimation, hierarchical/multilevel modeling, MCMC sampling (NUTS), variational inference, posterior predictive checks, prior predictive checks, model comparison (WAIC, LOO), and uncertainty quantification."
disable-model-invocation: true
---

# PyMC

Probabilistic programming framework for Bayesian statistical modeling, hierarchical regression, MCMC posterior sampling (NUTS via PyTensor), and rigorous convergence diagnostics (ArviZ).

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Prior Predictive Check First**: Always sample and inspect the prior distribution (`pm.sample_prior_predictive()`) before touching observed data to ensure priors span physically plausible bounds without degenerate extremes.
2. **Convergence Gates**: Never accept MCMC results without validating diagnostics:
   - Rank-normalized $\hat{R} < 1.01$ across all parameters.
   - Bulk and Tail Effective Sample Size $\text{ESS} > 400$ ($> 100$ per chain).
   - Zero divergent transitions. Any divergence requires reparameterization (e.g. non-centered parameterization) or increasing `target_accept` ($\ge 0.95$).
3. **Posterior Predictive Validation**: Simulate from the posterior (`pm.sample_posterior_predictive()`) to confirm the model reproduces the observed distribution features.
4. **Model Comparison**: Compare models using leave-one-out cross-validation (`az.compare(...)`, which compares models on PSIS-LOO ELPD in ArviZ 1.x). Never select models purely based on in-sample log-likelihood.

---

## Quick Reference Pattern

```python
import pymc as pm
import arviz as az

# 1. Define model with explicit coordinates
coords = {"group": ["A", "B", "C"]}
with pm.Model(coords=coords) as model:
    # Priors
    mu_global = pm.Normal("mu_global", mu=0.0, sigma=1.0)
    sigma_group = pm.HalfNormal("sigma_group", sigma=1.0)
    offset = pm.Normal("offset", mu=0.0, sigma=1.0, dims="group")
    
    # Non-centered hierarchical parameterization
    mu_group = pm.Deterministic("mu_group", mu_global + offset * sigma_group, dims="group")
    sigma_obs = pm.Exponential("sigma_obs", lam=1.0)
    
    # Likelihood
    y_obs = pm.Normal("y_obs", mu=mu_group[group_idx], sigma=sigma_obs, observed=y_data)

    # 2. Sample posterior with NUTS
    idata = pm.sample(draws=1000, tune=1000, chains=4, target_accept=0.9, random_seed=42)

# 3. Audit convergence diagnostics
summary = az.summary(idata, var_names=["mu_global", "sigma_group"])
divergences = idata.sample_stats.diverging.sum().item()
print(f"Divergences: {divergences}, Max R-hat: {summary['r_hat'].max():.3f}")
```

---

## Bundled CLI Tool Suite (`scripts/`)

- `scripts/model_diagnostics.py`: Evaluates trace NetCDF files for divergences, $\hat{R}$, and ESS thresholds.
- `scripts/model_comparison.py`: Computes PSIS-LOO and WAIC comparison tables across competing model traces.

---

## Reference Guides

- [`references/standard_workflow.md`](references/standard_workflow.md) — End-to-end 6-stage Bayesian workflow (prior check to model comparison).
- [`references/model_patterns.md`](references/model_patterns.md) — Linear, hierarchical, robust (Student-t), mixture, and survival models.
- [`references/sampling_inference.md`](references/sampling_inference.md) — Tuning NUTS, step size, initialization, variational inference (ADVI).
- [`references/distributions.md`](references/distributions.md) — Common PyMC prior and likelihood distributions with support intervals.

---

## Vault Integration

Downstream posterior summaries, parameter credibilities, and model comparison tables feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
