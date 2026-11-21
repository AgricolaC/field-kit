# Experimental Design Lens

Pre-data-collection study architecture: treatment assignment, nuisance-factor blocking, and multi-factor Design of Experiments (DOE) matrices.

## Fisher's Triad

1. **Randomization**: Assign units randomly so measured and unmeasured confounders balance in expectation.
2. **Replication**: Repeat independently at the unit of randomization. Never commit pseudoreplication (e.g., 100 cells from 3 mice is $n = 3$, not $n = 300$).
3. **Blocking / Local Control**: Group units by nuisance variance (day, batch, plate, site, operator) and randomize within blocks.

## Design Selection

| Objective | Recommended Design | Sub-Reference |
|---|---|---|
| Compare discrete treatments ($k \le 4$) | Completely Randomized or Randomized Block | [`experimental-design/randomization_and_blocking.md`](experimental-design/randomization_and_blocking.md) |
| Within-subject sequence with washout | Crossover / Repeated Measures | [`experimental-design/design_types.md`](experimental-design/design_types.md) |
| Group-level assignment (clinics, litters) | Cluster Randomized | [`experimental-design/design_types.md`](experimental-design/design_types.md) |
| Screen many factors ($k \ge 5$) cheaply | Fractional Factorial / Plackett-Burman | [`experimental-design/factorial_and_doe.md`](experimental-design/factorial_and_doe.md) |
| Quantify main effects & interactions | Full $2^k$ Factorial | [`experimental-design/factorial_and_doe.md`](experimental-design/factorial_and_doe.md) |
| Optimize continuous response curvature | Central Composite / Box-Behnken (RSM) | [`experimental-design/factorial_and_doe.md`](experimental-design/factorial_and_doe.md) |
| Multi-stage trials with interim stops | Group Sequential / Adaptive | [`experimental-design/sequential_and_adaptive.md`](experimental-design/sequential_and_adaptive.md) |

## Verified Scripts (`../scripts/`)

```bash
# Seeded permuted-block or cluster allocation schedule (requires numpy, pandas)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/randomization.py" --method block --n 60 --arms treatment,control --ratio 2,1 --seed 42 --output schedule.csv

# Seeded DOE matrix in real factor units (requires numpy, pandas, pyDOE3)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/doe_designs.py" --design two_level --factors '{"temp_C":[20,60],"conc_mM":[1,10],"pH":[6,8]}' --seed 42 --output runs.csv
```

Both scripts also expose importable Python helpers (`block_randomization`, `stratified_block_randomization`, `cluster_randomization`, `two_level_factorial`, `fractional_factorial`, `plackett_burman`, `central_composite`, `box_behnken`, `latin_hypercube`).

## Structural Failure Modes

- **Pseudoreplication**: Analyzing technical subsamples as independent biological replicates.
- **Nuisance Confounding**: Aligning treatment arms with batches, days, or plate positions.
- **Unchecked Aliasing**: Treating Resolution III/IV screening effects as unconfounded main effects.
- **Linear Optimization Bias**: Searching for an interior optimum without center/axial points.
