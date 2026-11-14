# 0006 — Vault Conflict & Linting Engine Deepening

**Status:** Accepted

## Context

Knowledge conflict linting in `plugins/vault/scripts/` was split across four files (`lint.py`, `conflict_detectors.py`, `conflict_ledger.py`, `conflict_render.py`). While `conflict_ledger.py` introduced formal `ScanScope` and `VaultState` objects, the boundary between detectors, ledger reconciliation, and rendering remained porous:
- Communication between modules relied on untyped, mutating dictionaries (`{"id": ..., "status": ...}`).
- `conflict_render.py` (92 lines) was a shallow pass-through that took raw dictionaries and emitted Markdown without owning domain logic.
- `detect_orphans_and_deadlinks` in `conflict_detectors.py` performed direct filesystem I/O and file mutations (`auto_fix=True`), breaking the purported purity of the detector module.
- `lint.py` was merely an external glue coordinator tying the three files together.

## Decision Drivers

- Enforce end-to-end type safety: eliminate untyped, mutating dictionary pipelines between conflict modules.
- Encapsulate file mutations and auto-fixing: keep wikilink repairs and conflict dashboard generation private to the linting engine.
- Establish the test surface at `lint_vault`: callers and tests cross the single linting entry point.
- Delete shallow helper modules where complexity vanishes under the deletion test.

## Considered Options

| Option | Pros | Cons |
|---|---|---|
| **Option A (Full collapse into deep `lint.py`)** | Consolidates detection, ledger lifecycle, auto-fixes, and dashboard generation into a single module returning a typed `LintReport`. Eliminates untyped dictionary leakage. | Makes `lint.py` larger (~450 lines). |
| **Option B (Preserve `conflict_detectors.py` separately)** | Allows unit-testing regexes in isolation. | Preserves untyped dictionary passing across module seams; leaves auto-fix side effects in an awkward middle ground. |
| **Option C (Status quo with typed dataclasses)** | Adds typing without moving files. | Preserves three shallow helper files and coordination glue in `lint.py`. |

## Decision

**Chosen: Option A** — Collapse `conflict_detectors.py`, `conflict_ledger.py`, and `conflict_render.py` into a single deep module: `plugins/vault/scripts/lint.py`. The public interface is a single function `lint_vault(vault_path: Path, auto_fix: bool = False, single_doc: Optional[str] = None) -> LintReport`. Detection algorithms, ledger history reconciliation (`ScanScope`, `VaultState`), link repairs, `conflicts.json` persistence, and `conflicts.md` dashboard generation become internal implementation details.

## Consequences

**Positive:**
- Locality: all conflict definitions, ledger transitions, and formatting rules concentrate in one place.
- Leverage: callers invoke `lint_vault()` and receive a strongly-typed `LintReport` value object.
- Untyped dictionary mutations across file boundaries are completely eliminated.
- Two shallow modules (`conflict_ledger.py` and `conflict_render.py`) are deleted.

**Negative:**
- `lint.py` absorbs ~400 lines of detection heuristics and SQL queries.

**Neutral:**
- The on-disk dashboard (`.understory/conflicts.md`) and state file (`.understory/conflicts.json`) formats remain byte-for-byte compatible.
