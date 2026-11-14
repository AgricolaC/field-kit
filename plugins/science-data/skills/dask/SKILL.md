---
name: dask
description: "Distributed computing for larger-than-RAM pandas/NumPy workflows. Use when you need to scale existing pandas/NumPy code beyond memory or across clusters. Best for parallel file processing, distributed ML, integration with existing pandas code. For out-of-core analytics on single machine use vaex; for in-memory speed use polars."
disable-model-invocation: true
---

# Dask

Parallel and distributed computing engine for larger-than-memory analytics, scaling familiar pandas (`dd.DataFrame`), NumPy (`da.Array`), and generic task graphs (`distributed.Client`).

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Right Tool Selection**: For fast single-machine tabular queries, prefer [`science-data:polars`](../polars/SKILL.md). Use Dask when datasets exceed RAM, require distributed clusters, or heavily rely on pandas/NumPy legacy code.
2. **Chunk Size Discipline**: Target 100 MB – 250 MB per partition/chunk in memory. Avoid millions of tiny tasks (graph overhead) and oversized partitions (worker OOM).
3. **Execution Boundary**: Keep computation lazy until reduction. Avoid `.compute()` on unreduced collections; write partitioned Parquet using `.to_parquet()` instead.
4. **Client Lifecycle**: When using `distributed`, always budget worker memory limits and close `client.close()` when tasks finish.

---

## Quick Reference Pattern

```python
import dask.dataframe as dd
from dask.distributed import Client

# 1. Initialize local distributed cluster
client = Client(n_workers=4, threads_per_worker=2, memory_limit="4GB")

# 2. Read partitioned dataset lazily
ddf = dd.read_parquet("s3://bucket/data/*.parquet", columns=["date", "user_id", "amount"])

# 3. Apply distributed transformations
summary = (
    ddf[ddf["amount"] > 0]
    .groupby("user_id")
    .agg({"amount": ["count", "mean", "sum"]})
)

# 4. Save result or compute small aggregate
summary.to_parquet("s3://bucket/output/summary/")
client.close()
```

---

## Reference Guides

- [`references/dataframes.md`](references/dataframes.md) — Dask DataFrame reading, partition tuning, joins, and aggregations.
- [`references/arrays.md`](references/arrays.md) — Multi-dimensional chunked array computations and linear algebra.
- [`references/bags.md`](references/bags.md) — Unstructured/semi-structured text, JSON, and log streaming pipelines.
- [`references/futures.md`](references/futures.md) — Low-level task graph submission, dynamic workflows, and distributed actors.
- [`references/schedulers.md`](references/schedulers.md) — Synchronous, threaded, multiprocessing, and distributed cluster configurations.
- [`references/best-practices.md`](references/best-practices.md) — Memory budgeting, dashboard inspection, task graph optimization.

---

## Vault Integration

Downstream computational traces and distributed benchmark metrics feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
