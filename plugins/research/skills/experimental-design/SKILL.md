---
name: experimental-design
description: "Design experiments and studies BEFORE data is collected — choosing a design, randomizing, blocking, and laying out treatment combinations so results are interpretable. Use whenever someone is planning a study, asks how to assign subjects/samples to groups, mentions randomization, blocking, stratification, controls, factorial or fractional-factorial designs, design of experiments (DOE), screening many factors, response-surface optimization, crossover or repeated-measures or split-plot designs, cluster/group randomization, Latin squares, plate layouts, batch/run-order effects, replication vs. pseudoreplication, or sequential/adaptive/group-sequential designs. Trigger even for informal phrasings like \"how should I set up this experiment\", \"how do I avoid confounding\", \"what's the best way to test these 6 factors\", or \"assign these mice to conditions\". For computing the sample size or power once the design is chosen, use statistical-power; for analyzing data already collected, use statistical-analysis."
disable-model-invocation: true
---

# Experimental Design

Pre-data collection study architecture: treatment assignment, nuisance factor blocking, and multi-factor layout to license causal inferences and prevent confounding.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. Surface exact failure modes immediately.

---

## Core Principles (Fisher's Triad)

1. **Randomization**: Assign units to conditions randomly so known and unknown confounders balance in expectation.
2. **Replication**: Independent repetition at the unit of randomization. **Avoid pseudoreplication**: repeated measurements on the same biological or mechanical unit are subsamples, not independent replicates ($n$).
3. **Blocking / Local Control**: Group units by nuisance variance (day, batch, site, plate) and randomize within blocks to remove nuisance noise from the error term.

---

## Design Selection Guide

| Objective | Recommended Design | Reference File |
|---|---|---|
| Compare discrete treatments ($k \le 4$) | Completely Randomized or Randomized Block | [`references/randomization_and_blocking.md`](references/randomization_and_blocking.md) |
| Within-subject sequence with washout | Crossover / Repeated Measures | [`references/design_types.md`](references/design_types.md) |
| Group-level assignment (clinics, litters) | Cluster Randomized | [`references/design_types.md`](references/design_types.md) |
| Screen many factors ($k \ge 5$) cheaply | Fractional Factorial / Plackett-Burman | [`references/factorial_and_doe.md`](references/factorial_and_doe.md) |
| Quantify main effects & all interactions | Full $2^k$ Factorial | [`references/factorial_and_doe.md`](references/factorial_and_doe.md) |
| Optimize continuous response curvature | Central Composite or Box-Behnken (RSM) | [`references/factorial_and_doe.md`](references/factorial_and_doe.md) |
| Multi-stage trials with interim stops | Group Sequential / Adaptive | [`references/sequential_and_adaptive.md`](references/sequential_and_adaptive.md) |

---

## Execution: Generating Schedules and Matrices

Two deterministic, seeded scripts in `scripts/` produce reproducible layouts.

### 1. Allocation Schedules (`scripts/randomization.py`)

```python
from randomization import (
    simple_randomization, block_randomization,
    stratified_block_randomization, cluster_randomization, arm_balance,
)

# Permuted blocks for balanced enrollment (n=60)
sched = block_randomization(n=60, arms=["treatment", "control"], seed=42)

# Stratified blocking across prognostic strata
sched = stratified_block_randomization({"siteA": 30, "siteB": 30},
                                       arms=["drug", "placebo"], ratio=(2, 1), seed=42)
arm_balance(sched)
sched.to_csv("allocation_schedule.csv", index=False)
```

### 2. Design of Experiments Matrices (`scripts/doe_designs.py`)

Requires `numpy`, `pandas`, `pyDOE3`.

```python
from doe_designs import two_level_factorial, plackett_burman, central_composite

# Full 2^3 factorial with randomized run order
factors = {"temp_C": (20, 60), "conc_mM": (1, 10), "pH": (6, 8)}
design = two_level_factorial(factors, seed=42)

# Central composite response surface (inspect face parameter: circumscribed vs faced)
rsm = central_composite({"temp_C": (20, 60), "conc_mM": (1, 10)}, seed=42)
rsm.to_csv("experimental_runs.csv", index=False)
```

---

## Structural Failure Modes to Prevent

1. **Pseudoreplication**: Analyzing subsamples as independent units (e.g., 100 cells across 3 mice is $n=3$, not $n=300$).
2. **Nuisance Confounding**: Aligning experimental conditions with batches, days, or plate edges.
3. **Unchecked Aliasing**: Confounding main effects with two-factor interactions in Resolution III/IV screening.
4. **Optimizing Without Curvature**: Assuming linear responses when identifying internal optima.

---

## 8-Step Study Design Workflow

1. **Specify Target**: Unit of randomization, independent replicate level, primary estimand.
2. **Enumerate Nuisance Factors**: List batch, operator, plate, instrument, and time sources.
3. **Select Topology**: Choose factorial, block, crossover, or cluster structure.
4. **Power Planning**: Determine $n$ at replicate level via [`science-math:statistical-power`](../../../science-math/skills/statistical-power/SKILL.md).
5. **Generate Layout**: Run seeded `randomization.py` or `doe_designs.py`.
6. **Randomize Run Order**: Counteract instrument drift and position effects.
7. **Preregister**: Archive seeded schedule for auditable confirmation.
8. **Specify Statistical Model**: Ensure analysis model matches blocking and nesting structure.

---

## Vault Integration

Downstream findings, models, and protocols feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
