---
name: zarr-python
description: "Chunked, compressed, N-dimensional arrays for Python with support for Zarr V2 and V3 specifications. Use for large array storage, out-of-core computing, parallel I/O, cloud-native data (S3/GCS), and integration with NumPy, Dask, and Xarray. Best for multi-dimensional scientific data (climate, microscopy, genomics) that exceeds memory or requires distributed access."
disable-model-invocation: true
---

# Zarr Python

Chunked, compressed, N-dimensional array storage format designed for parallel I/O, cloud-native object stores (S3, GCS, Azure), and out-of-core scientific computation with Dask and Xarray.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Chunk Shape Alignment**: Align chunk dimensions with primary access patterns (e.g., temporal slices vs spatial planes). Target uncompressed chunk sizes of 10 MB – 100 MB.
2. **Compression Selection**: Use Blosc with `zstd` for high-throughput numeric data; use `lz4` when decompression speed is the bottleneck.
3. **Specification Awareness**: Know whether working in Zarr V2 or Zarr V3 format (`zarr_format=3`). V3 introduces sharding codecs and enhanced metadata schemas.
4. **Cloud-Native Access**: In Zarr Python v3, pass `use_consolidated=True` to `zarr.open_group(...)` (or `consolidated=True` when opening via Xarray) to read consolidated metadata from cloud object storage and eliminate round-trip latency.

---

## Quick Reference Pattern

```python
import zarr
from zarr.storage import LocalStore
from zarr.codecs import BloscCodec, BloscShuffle
import numpy as np

# 1. Create chunked, compressed array
store = LocalStore("data/experiment.zarr")
root = zarr.group(store=store)
data = root.create_array(
    "sensor_readings",
    shape=(10000, 512, 512),
    chunks=(100, 256, 256),
    dtype="float32",
    compressors=BloscCodec(cname="zstd", clevel=5, shuffle=BloscShuffle.bitshuffle)
)

# 2. Append or write slices
data[0:100, :, :] = np.random.randn(100, 512, 512).astype("float32")

# 3. Consolidate metadata for fast remote reads
zarr.consolidate_metadata(store)

# 4. Fast read with consolidated metadata
root_read = zarr.open_group("data/experiment.zarr", mode="r", use_consolidated=True)
sample = root_read["sensor_readings"][0, :10, :10]
```

---

## Reference Guides

- [`references/api_reference.md`](references/api_reference.md) — Array creation, slicing, groups, and attributes.
- [`references/chunking_and_compression.md`](references/chunking_and_compression.md) — Chunk geometry optimization, Blosc/zstd compressor selection, sharding.
- [`references/storage_backends.md`](references/storage_backends.md): LocalStore, ZipStore, S3/fsspec integration, and consolidated metadata.
- [`references/performance_and_patterns.md`](references/performance_and_patterns.md) — Parallel writes, thread safety, and cache tuning.
- [`references/integration.md`](references/integration.md) — Interoperability with Dask, Xarray, and PyTorch dataloaders.
- [`references/v3_migration.md`](references/v3_migration.md) — Zarr V3 specification changes, migration guide, and compatibility shims.

---

## Vault Integration

Downstream tensor schemas, chunk layout specifications, and benchmark metrics feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
