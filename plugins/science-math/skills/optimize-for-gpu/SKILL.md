---
name: optimize-for-gpu
description: "GPU-accelerates scientific Python on NVIDIA hardware and verifies that the result is correct and faster. Use for CUDA/GPU optimization; CPU-bound NumPy, SciPy, pandas, scikit-learn, NetworkX, scikit-image, vector-search, image-processing, graph, simulation, or file-I/O workloads; CuPy, cuDF, cuML, cuGraph, cuVS, cuCIM, KvikIO, Warp, Newton, Numba-CUDA, or RAFT questions; and profiling, memory-transfer, kernel, or multi-GPU bottlenecks. Also use when large data-parallel Python code is slow and GPU acceleration is a plausible option, even if the user does not name CUDA."
disable-model-invocation: true
---

# GPU Optimization for Python

Evidence-driven GPU acceleration framework for NVIDIA hardware, mapping CPU bottlenecks (NumPy, SciPy, Pandas, scikit-learn) to GPU drop-in libraries (CuPy, cuDF, cuML, cuGraph, cuVS, Warp) with strict end-to-end synchronization benchmarking.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Profile First, Don't Guess**: Identify whether the bottleneck is compute-bound, memory-bandwidth-bound, or PCIe-transfer-bound. Small arrays ($< 10^5$ elements) are almost always slower on GPU due to launch overhead.
2. **Smallest Suitable Layer**: Prefer existing RAPIDS drop-in replacements over writing custom CUDA kernels:
   - NumPy $\to$ `cupy`
   - Pandas $\to$ `cudf`
   - scikit-learn $\to$ `cuml`
   - NetworkX $\to$ `cugraph`
   - Vector search (Faiss) $\to$ `cuvs`
   - Differentiable physics/mesh simulation $\to$ `warp`
3. **Synchronize Benchmarks**: GPU operations are asynchronous. Never benchmark with simple Python `time.time()`. Always call `cp.cuda.Stream.null.synchronize()` before and after timed sections, or use CUDA events.
4. **Zero-Copy Memory Discipline**: Minimize host-to-device transfers. Keep intermediate tensors on device throughout multi-stage pipelines; use Unified Memory (`cupy.cuda.alloc_managed`) or KvikIO for direct GPU NVMe/S3 reads.

---

## Quick Reference Pattern

```python
import cupy as cp
import time

# 1. Warm-up and synchronization
x_gpu = cp.random.randn(5000, 5000, dtype=cp.float32)
y_gpu = cp.random.randn(5000, 5000, dtype=cp.float32)
_ = cp.matmul(x_gpu, y_gpu)
cp.cuda.Stream.null.synchronize()

# 2. Synchronized CUDA Event Benchmarking
start = cp.cuda.Event()
end = cp.cuda.Event()

start.record()
result = cp.matmul(x_gpu, y_gpu)
end.record()
end.synchronize()

elapsed_ms = cp.cuda.get_elapsed_time(start, end)
print(f"GPU Matmul Time: {elapsed_ms:.2f} ms")
```

---

## Reference Guides

- [`references/decision_framework.md`](references/decision_framework.md) — When to accelerate, memory transfer math, selecting RAPIDS vs custom kernels.
- [`references/cupy.md`](references/cupy.md) — CuPy array operations, custom RawKernels, ElementwiseKernel.
- [`references/cudf.md`](references/cudf.md) — cuDF GPU DataFrame operations, pandas accelerator mode, groupbys.
- [`references/cuml.md`](references/cuml.md) — GPU machine learning algorithms (Random Forests, UMAP, DBSCAN, SVD).
- [`references/cugraph.md`](references/cugraph.md) — Large-scale GPU graph analytics and centrality algorithms.
- [`references/cuvs.md`](references/cuvs.md) — GPU vector search, nearest neighbor indexing (CAGRA, IVFPQ).
- [`references/warp.md`](references/warp.md) — Differentiable GPU simulation, spatial kernels, and mesh queries.
- [`references/kvikio.md`](references/kvikio.md) — GPUDirect Storage (GDS) high-throughput bypass of host RAM.

---

## Vault Integration

Downstream GPU acceleration benchmarks, kernel profiles, and architecture decisions feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
