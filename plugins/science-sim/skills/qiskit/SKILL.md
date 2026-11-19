---
name: qiskit
description: "Author, transpile, verify, and run quantum circuits using modern Qiskit 1.x patterns (SamplerV2, EstimatorV2). Use when developing quantum circuits, optimizing for hardware coupling maps and basis gates, running local statevector or Aer simulations, migrating legacy Qiskit 0.x code, or inspecting IBM Quantum runtime backends."
disable-model-invocation: true
---

# Qiskit

Quantum computing SDK for building, transpiling, and executing quantum circuits with modern Qiskit 1.x primitives (`SamplerV2`, `EstimatorV2`) and deterministic noise modeling.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Modern Qiskit 1.x Only**: Never use deprecated Qiskit 0.x idioms (`execute()`, `qiskit.Aer.get_backend()`, `qiskit.QuantumCircuit.bind_parameters()`). Use `transpile()` and V2 Primitives (`SamplerV2`, `EstimatorV2`).
2. **Explicit Transpilation**: Always target a specific backend or coupling map with an explicit optimization level (`optimization_level=1..3`) before execution.
3. **Local Simulation Gate**: Verify all circuits locally with `qiskit.primitives.StatevectorSampler` or `StatevectorEstimator` before submitting jobs to physical IBM Quantum hardware.
4. **Observable Hermiticity**: In `EstimatorV2`, ensure all target operators are explicitly Hermitian and expressed via `SparsePauliOp`.

---

## Bundled CLI Tool Suite (`scripts/`)

| Tool | Command | Purpose |
|---|---|---|
| **Environment Check** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/qiskit/scripts/check_environment.py"` | Audits Qiskit 1.x, Aer, and IBM provider dependencies |
| **Local Primitives Runner** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/qiskit/scripts/run_local_primitives.py"` | Runs verification benchmarks on local statevector primitives |
| **Runtime Inspector** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/qiskit/scripts/inspect_runtime.py"` | Queries IBM Quantum backend availability and queue status |

---

## Reference Guides

- [`references/setup.md`](references/setup.md) — Installation, Qiskit 1.x environment verification, and credential handling.
- [`references/circuits.md`](references/circuits.md) — Modern circuit construction, parametric circuits, and classical registers.
- [`references/transpilation.md`](references/transpilation.md) — PassManager, routing, optimization levels, basis gate translation.
- [`references/primitives.md`](references/primitives.md) — SamplerV2 and EstimatorV2 execution patterns and PUB structures.
- [`references/backends.md`](references/backends.md) — Local Aer simulators, fake backends, and cloud runtime interfaces.
- [`references/algorithms.md`](references/algorithms.md) — VQE, QAOA, phase estimation, and quantum state tomography.
- [`references/migration.md`](references/migration.md) — Migrating legacy 0.x code to modern 1.x APIs.
- [`references/patterns.md`](references/patterns.md) — Hardware-efficient ansätze, error mitigation, and zero-noise extrapolation.
- [`references/visualization.md`](references/visualization.md) — Circuit drawing, Bloch sphere projection, and state histograms.
- [`references/testing.md`](references/testing.md) — Unit testing quantum circuits with pytest and synthetic matrices.
- [`references/sources.md`](references/sources.md) — Official documentation, API specifications, and benchmark citations.

---

## Vault Integration

Downstream circuit topologies, operator expectation values, and quantum fidelity benchmarks feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
