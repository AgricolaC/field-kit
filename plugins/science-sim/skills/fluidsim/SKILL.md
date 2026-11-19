---
name: fluidsim
description: "Plan, configure, inspect, restart, and analyze bounded FluidSim computational-fluid-dynamics simulations with explicit numerical-validity and HPC safety checks. Use for FluidSim solver selection, parameter review, FFT/MPI setup, output diagnostics, or restart compatibility."
disable-model-invocation: true
---

# FluidSim

Computational fluid dynamics (CFD) simulation framework for Cartesian pseudospectral solvers with rigorous numerical stability, CFL bounding, FFT/MPI resource budgeting, and provenance tracking.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Physical Contract First**: Define governing equations, nondimensional numbers (Re, Pr, Ra), boundary conditions, initial fields, and acceptance tolerances before simulation.
2. **Pilot Before Scaling**: Always execute a tiny serial pilot with strict CPU/memory caps before considering multi-node MPI scaling.
3. **Numerical Convergence Gates**: Monitor CFL condition, dissipation spectra tails, conservation invariants (energy, enstrophy), and divergence constraints at every checkpoint.
4. **Safety & Resource Guardrails**: Run the resource estimator and configuration validator before generating dry-run scripts.

---

## Bundled CLI Tool Suite (`scripts/`; run from your project directory)

| Stage | Command | Action |
|---|---|---|
| **Validate Config** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/fluidsim/scripts/solver_config_validator.py" --config config.json` | Validates solver schema, CFL, and boundary bounds |
| **Estimate Resources** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/fluidsim/scripts/grid_resource_estimator.py" --config config.json` | Computes memory footprint, FFT grid sizes, and disk rate |
| **Generate Dry-Run** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/fluidsim/scripts/simulation_dry_run.py" --config config.json` | Produces vetted, executable simulation runner script |
| **Energy & Budgets** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/fluidsim/scripts/budget_summary.py" --path sim_dir/` | Analyzes enstrophy, dissipation, and kinetic energy |
| **Audit Outputs** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/fluidsim/scripts/output_inventory.py" --path sim_dir/` | Inventories HDF5 output files, state saves, and manifests |
| **Restart Check** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/fluidsim/scripts/restart_compatibility.py" --source state.h5 --target-config config.json` | Validates mesh resolution and time compatibility for resume |

---

## Reference Guides

- [`references/solvers.md`](references/solvers.md) — Available pseudospectral solvers (ns2d, ns3d, stratified, waves).
- [`references/parameters.md`](references/parameters.md) — Grid resolutions, time-stepping parameters, and forcing schemas.
- [`references/simulation_workflow.md`](references/simulation_workflow.md) — Step-by-step execution protocol from pilot to production.
- [`references/output_analysis.md`](references/output_analysis.md) — Inspecting spectra, field slices, and time-series outputs.
- [`references/advanced_features.md`](references/advanced_features.md) — MPI parallelization, FFTW/pfft backends, custom forcing.
- [`references/installation.md`](references/installation.md) — Compiler toolchains, MPI libraries, and Python virtual environment setup.

---

## Vault Integration

Downstream simulation parameters, conservation metrics, and stability regimes feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
