# 0005 — Pursuit Drill Subsystem Deepening

**Status:** Superseded by ADR-0011

## Context

The pursuit drill subsystem in `plugins/vault/scripts/` was fragmented across four shallow modules (`drill_inventory.py`, `drill_log.py`, `drill_policy.py`, `drill_render.py`), totaling under 500 lines of code. `drill_policy.py` was extracted as pure functions without file I/O for testability, but this forced the caller (`vault_cli.py`) to become an orchestration coordinator (`_drill_state`) that manually reads logs, scans cards, derives statuses, evaluates horizon regimes, computes rankings, and writes `Error Ledger.md`. This leaked internal execution dependencies into the CLI layer, scattered drill invariants across four files, and bloated `vault_cli.py`.

## Decision Drivers

- Enforce high locality: all pursuit drill invariants (retrieval practice, horizon regimes, 3 clean reps graduation, superseding log entries) must concentrate in a single module.
- Provide high leverage for callers: `vault_cli.py` subcommands must invoke single-method interfaces rather than coordinating multiple low-level modules.
- The interface is the test surface: tests should verify observable drill outcomes and state transitions against a deep interface across a filesystem fixture, eliminating shallow unit tests on pure function fragments.
- Avoid hypothetical seams: only one persistence backend exists (`attempts.jsonl`); ports and adapters are unjustified.

## Considered Options

| Option | Pros | Cons |
|---|---|---|
| **Option A (Collapse into deep `drill.py`)** | Single deep module; encapsulates card scanning, attempt logging, horizon policy, and ledger rendering behind 4 public methods. `vault_cli.py` drops 100 lines of glue. | Combines file I/O and state derivation in one file. |
| **Option B (Maintain Ports & Adapters split)** | Keeps pure policy decoupled from filesystem. | Creates a hypothetical seam with only one adapter; requires caller to wire adapters; preserves shallowness. |
| **Option C (Keep current 4 modules, add facade)** | Low code movement. | Preserves four shallow files; facade adds another layer of indirection. |

## Decision

**Chosen: Option A** — Consolidate `drill_inventory.py`, `drill_log.py`, `drill_policy.py`, and `drill_render.py` into a single deep module: `plugins/vault/scripts/drill.py`. The class `PursuitDrill` encapsulates all file I/O, item discovery, regime calculation, and markdown generation behind four focused public methods: `status()`, `rank()`, `record_attempt()`, and `next_card()`.

## Consequences

**Positive:**
- Locality: all pursuit drill domain logic resides in one module.
- Leverage: `vault_cli.py` shrinks by ~100 lines of glue; subcommands map 1:1 to `PursuitDrill` methods.
- Deletion test: 4 shallow module files are deleted; complexity vanishes rather than scattering.
- Testing: tests cross the true seam callers use.

**Negative:**
- Existing unit tests targeting internal `drill_policy` functions must be replaced with tests against `PursuitDrill`.

**Neutral:**
- The on-disk formats (`attempts.jsonl`, `PURSUIT.md`, `Error Ledger.md`) and CLI subcommand signatures remain byte- and argument-compatible.
