---
name: umap-learn
description: "Use UMAP-learn for nonlinear dimensionality reduction, 2D/3D embeddings, clustering preprocessing, supervised or semi-supervised UMAP, DensMAP, AlignedUMAP, and Parametric UMAP workflows."
disable-model-invocation: true
---

# UMAP-Learn

Manifold learning and non-linear dimensionality reduction framework preserving both local cluster neighborhoods and global continuum topologies for high-dimensional scientific data visualization and clustering preprocessing.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Preprocessing Match to Metric**:
   - For Euclidean metric: Always standardize features (`StandardScaler()`) to prevent high-variance columns from distorting distance manifolds.
   - For high-dimensional sparse text/count vectors: Use `metric="cosine"` or `metric="hellinger"` without variance scaling.
2. **Hyperparameter Tuning Balance**:
   - `n_neighbors`: Controls local vs global balance. Small values (5–15) focus on microscopic local structure; large values (30–100) capture macroscopic global manifold geometry.
   - `min_dist`: Controls embedding tightness. Small values (0.01–0.1) pack points into dense clusters (ideal for downstream HDBSCAN); larger values (0.5–0.8) prevent crowding (ideal for visualization).
3. **Reproducibility Contract**: Numba JIT multi-threading can introduce non-determinism. To ensure bitwise reproducible embeddings, set `random_state=42` and `n_jobs=1`.
4. **Out-of-Sample Projection**: Unlike t-SNE, UMAP learns a generalizable manifold map: use `reducer.transform(X_new)` to project new points into an existing embedding space.

---

## Quick Reference Pattern

```python
import umap
from sklearn.preprocessing import StandardScaler

# 1. Fit scaler on training features only
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# 2. Fit UMAP manifold model with fixed seed
reducer = umap.UMAP(
    n_neighbors=30,
    min_dist=0.1,
    n_components=2,
    metric="euclidean",
    random_state=42
)
embedding = reducer.fit_transform(X_scaled)

# 3. Project new unseen test samples using the training scaler
test_embedding = reducer.transform(scaler.transform(X_test))
```

---

## Reference Guides

- [`references/api_reference.md`](references/api_reference.md) — Comprehensive API reference, DensMAP, AlignedUMAP, ParametricUMAP, and supervised embeddings.

---

## Vault Integration

Downstream manifold embeddings, cluster distributions, and dimensionality reduction projections feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
