---
name: scikit-learn
description: "Classical machine learning with scikit-learn. Use for classification, regression, clustering, dimensionality reduction, feature preprocessing, model evaluation, hyperparameter tuning, and production pipeline creation. Best for tabular data, baseline models, statistical learning, and interpretable ML."
disable-model-invocation: true
---

# Scikit-Learn

Classical machine learning framework for tabular datasets, predictive modeling, statistical preprocessing, cross-validation, and leak-free production pipelines.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Strict Data Leakage Prevention**: Never fit transformers (imputers, scalers, encoders) on the full dataset before splitting. All preprocessing must be wrapped in a `sklearn.pipeline.Pipeline` or `ColumnTransformer` that is fit strictly on training folds.
2. **Proper Validation Strategy**: Select CV strategy based on data characteristics:
   - StratifiedKFold for imbalanced classification.
   - TimeSeriesSplit for temporal data (never random k-fold).
   - GroupKFold when samples share grouping/patient/subject IDs.
3. **Threshold & Metric Alignment**: Never evaluate imbalanced classification purely on accuracy. Use ROC-AUC, PR-AUC, or Matthews Correlation Coefficient (MCC).
4. **Deterministic Seeds**: Always set explicit `random_state` on stochastic estimators (RandomForest, LogisticRegression with solvers, KMeans).

---

## Quick Reference Pattern

```python
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_score

# 1. Feature-specific preprocessing branches
num_pipe = Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())])
cat_pipe = Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("ohe", OneHotEncoder(handle_unknown="ignore"))])

preprocessor = ColumnTransformer([("num", num_pipe, num_cols), ("cat", cat_pipe, cat_cols)])

# 2. Encapsulated pipeline
model_pipeline = Pipeline([
    ("prep", preprocessor),
    ("clf", HistGradientBoostingClassifier(random_state=42))
])

# 3. Stratified cross-validation
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
scores = cross_val_score(model_pipeline, X, y, cv=cv, scoring="roc_auc")
print(f"CV ROC-AUC: {scores.mean():.4f} +/- {scores.std():.4f}")
```

---

## Bundled CLI Tool Suite (`scripts/`)

- `scripts/classification_pipeline.py`: Runs cross-validated classification with baseline comparison.
- `scripts/clustering_analysis.py`: Performs k-means/DBSCAN clustering with silhouette and inertia sweeps.

---

## Reference Guides

- [`references/pipelines_and_composition.md`](references/pipelines_and_composition.md) — Pipeline, ColumnTransformer, FeatureUnion, custom transformers.
- [`references/model_evaluation.md`](references/model_evaluation.md) — Cross-validation schemes, ROC/PR curves, confusion matrices, metrics.
- [`references/preprocessing.md`](references/preprocessing.md) — Scaling, encoding, imputation, power transforms, outlier detection.
- [`references/supervised_learning.md`](references/supervised_learning.md) — Linear models, trees, ensembles, gradient boosting, SVMs.
- [`references/unsupervised_learning.md`](references/unsupervised_learning.md) — Clustering (KMeans, DBSCAN, HDBSCAN), PCA, t-SNE, isolation forests.

---

## Vault Integration

Downstream model performance metrics, feature importances, and validation baselines feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
