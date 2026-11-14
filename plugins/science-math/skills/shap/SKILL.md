---
name: shap
description: "Model interpretability and feature attribution using SHAP (SHapley Additive exPlanations). Use for TreeExplainer, LinearExplainer, DeepExplainer, ExactExplainer, and PermutationExplainer; beeswarm, waterfall, dependence, and force plots; interaction values; and verifying additive efficiency (sum(shap_values) == f(x) - E[f(x)])."
disable-model-invocation: true
---

# SHAP (SHapley Additive exPlanations)

Game-theoretic model interpretability framework attributing model predictions to individual features via Shapley values, ensuring local accuracy, consistency, and additive efficiency.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Explainer Selection Match**:
   - `TreeExplainer`: Fast, exact for tree ensembles (XGBoost, LightGBM, CatBoost, Scikit-Learn trees).
   - `LinearExplainer`: Exact for linear and logistic regression models with correlated features.
   - `PermutationExplainer` / `ExactExplainer`: Model-agnostic for arbitrary black-box functions.
   - `DeepExplainer`: Neural networks via DeepLIFT approximations.
2. **Additive Efficiency Check**: Verify the fundamental SHAP theorem on test samples:
   $$\sum_{i=1}^M \phi_i(x) + \mathbb{E}[f(X)] = f(x)$$
   Any mismatch indicates incorrect link function selection or background masking error.
3. **Background Data Sampling**: For model-agnostic explainers, use `shap.kmeans(X_train, 50)` or `shap.sample(X_train, 100)` rather than the full training set to prevent combinatorial slowdown.
4. **Distinguish Attribution from Causality**: Feature attributions explain what the model learned, not real-world causal mechanisms.

---

## Quick Reference Pattern

```python
import shap
from sklearn.ensemble import RandomForestClassifier

# 1. Fit estimator and instantiate TreeExplainer
model = RandomForestClassifier(random_state=42).fit(X_train, y_train)
explainer = shap.TreeExplainer(model, data=shap.sample(X_train, 100))

# 2. Compute Explanation object
explanation = explainer(X_test)

# 3. Global feature importance (beeswarm)
shap.plots.beeswarm(explanation, show=False)

# 4. Local prediction breakdown (waterfall for sample 0)
shap.plots.waterfall(explanation[0], show=False)

# 5. Audit additive efficiency
diff = (explanation[0].values.sum() + explanation[0].base_values) - model.predict_proba(X_test.iloc[[0]])[0, 1]
assert abs(diff) < 1e-4, "Additive efficiency violated!"
```

---

## Bundled CLI Tool Suite (`scripts/`)

- `scripts/tabular_report.py`: Generates comprehensive SHAP HTML/JSON report with summary beeswarm and top feature waterfalls.

---

## Reference Guides

- [`references/explainers.md`](references/explainers.md) — Exact vs approximate explainers, computational complexity, and backend selection.
- [`references/plots.md`](references/plots.md) — Beeswarm, waterfall, dependence, force, bar, and heatmap plots.
- [`references/data-maskers.md`](references/data-maskers.md) — Independent vs correlation-aware partition maskers.
- [`references/theory.md`](references/theory.md) — Axioms of Shapley values (efficiency, symmetry, dummy, additivity).
- [`references/troubleshooting.md`](references/troubleshooting.md) — Additive efficiency errors, link functions, memory profiling.

---

## Vault Integration

Downstream feature attribution rankings, interaction effects, and model explainability reports feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
