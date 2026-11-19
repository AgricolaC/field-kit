---
name: polars
description: "High-performance DataFrame library for Python ETL, analytics, and pandas migration. Use for expression-based data manipulation with lazy query optimization, parallel execution, streaming out-of-core processing, Arrow interoperability, and optional GPU execution."
disable-model-invocation: true
---

# Polars

High-performance DataFrame library built on Apache Arrow for multi-threaded, memory-efficient data processing, lazy query optimization, and fast pandas migration.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Lazy by Default**: Always prefer `scan_csv`, `scan_parquet`, `scan_ipc` over `read_*`. Build execution graphs and trigger execution with `.collect()` (or `.collect(engine="streaming")` for larger-than-RAM sets).
2. **Expression Composition**: Never loop rows or use Python functions with `map_elements` if an expression exists. Compose operations using `pl.col()`, `.when().then().otherwise()`, and `.over()` window functions.
3. **Memory Economy**: Inspect schema before reading (`pl.scan_parquet(...).collect_schema()`). Project columns (`.select()`) and push predicates (`.filter()`) as early as possible.
4. **Schema Discipline**: Validate column types, handle nulls explicitly (`.fill_null()`, `.is_not_null()`), and avoid implicit conversions.

---

## Quick Reference Pattern

```python
import polars as pl

# 1. Scan lazily
lf = pl.scan_parquet("data/*.parquet")

# 2. Build optimized query plan
query = (
    lf.filter(pl.col("timestamp") >= pl.datetime(2026, 1, 1))
    .with_columns(
        normalized_val=(pl.col("value") - pl.col("value").mean()).over("group_id"),
        category_label=pl.when(pl.col("score") > 0.8).then(pl.lit("high")).otherwise(pl.lit("low"))
    )
    .group_by("group_id", "category_label")
    .agg(
        record_count=pl.len(),
        mean_score=pl.col("score").mean(),
        p95_value=pl.col("value").quantile(0.95)
    )
    .sort("mean_score", descending=True)
)

# 3. Collect with streaming execution if needed
df = query.collect(engine="streaming")
```

---

## Reference Guides

- [`references/core_concepts.md`](references/core_concepts.md) — Expressions, contexts, lazy vs eager evaluation, execution plans.
- [`references/operations.md`](references/operations.md) — Filtering, sorting, joins, aggregations, and window functions.
- [`references/transformations.md`](references/transformations.md) — String manipulation, datetime parsing, array/list unnesting, struct columns.
- [`references/io_guide.md`](references/io_guide.md) — CSV, Parquet, IPC/Arrow, Excel, database reading and partitioned writing.
- [`references/pandas_migration.md`](references/pandas_migration.md) — Translating pandas idioms, anti-patterns, and memory pitfalls.
- [`references/best_practices.md`](references/best_practices.md) — Memory management, streaming execution, parallelization, and GPU acceleration.

---

## Vault Integration

Downstream analytical findings, derived features, and dataset summaries feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
