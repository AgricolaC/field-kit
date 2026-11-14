# Spec: Pursuit Drill Deepening

**Status:** approved (post-grill)  
**Date:** 2026-09-14  
**Surface:** `plugins/vault/scripts/drill.py`, `plugins/vault/scripts/vault_cli.py`  
**ADR:** [ADR-0005: Pursuit Drill Subsystem Deepening](../adr/0005-pursuit-drill-deepening.md)

---

## 1. Problem & Motivation

The pursuit drill subsystem previously scattered its logic across four shallow modules:
- `drill_inventory.py` (134 lines): Card frontmatter parsing and path discovery.
- `drill_log.py` (100 lines): JSONL attempt logging and superseding line resolution.
- `drill_policy.py` (179 lines): Pure functions for status derivation, horizon regimes, and ranking.
- `drill_render.py` (60 lines): Markdown ledger string formatter.

Because `drill_policy.py` deliberately refused file I/O, `vault_cli.py` was forced to act as an external state coordinator (`_drill_state`). It handled file paths, target date reading, item list unions, date arithmetic, ranking interleave checks, and markdown rendering. This leaked internal state derivation across the seam and created 5 separate test suites testing internal function seams rather than observable outcomes.

## 2. Invariants

1. **The attempt log is append-only.** Every write appends a JSON line. A correction carries `supersedes` naming the timestamp it replaces.
2. **Status is derived.** `ACTIVE`, `IN DRILL`, and `INOCULATED` are computed from the attempt log on every read. No stored state records them.
3. **`Error Ledger.md` is a generated view.** Regenerating the ledger from the same log produces identical output.
4. **All drill file I/O is internal.** Callers do not provide paths to `attempts.jsonl` or `PURSUIT.md`. Callers provide only the `pursuit_root` directory.
5. **CLI contracts are preserved.** `vault_cli.py drill {log,status,rank,next}` commands accept identical arguments and produce identical JSON outputs.

## 3. Public Seam & Interface

The four shallow modules are collapsed into `plugins/vault/scripts/drill.py`.

```python
@dataclass(frozen=True)
class ItemStatus:
    item: str
    status: str  # "ACTIVE" | "IN DRILL" | "INOCULATED"
    clean_reps: int
    last_attempt: Optional[str]
    last_outcome: Optional[str]
    last_confidence: Optional[float]

@dataclass(frozen=True)
class DrillReport:
    regime: str
    card_count: int
    unindexed_count: int
    unindexed_files: list[str]
    statuses: list[ItemStatus]
    malformed_lines: list[int]
    rendered_ledger: str

@dataclass(frozen=True)
class RankResult:
    items: list[ItemStatus]
    interleave_status: str  # "applied" | "relaxed" | "none"

@dataclass(frozen=True)
class NextCard:
    item: str
    module: Optional[str]
    card_path: Optional[Path]
    status: str
    clean_reps: int
    days_overdue: int

class PursuitDrill:
    """Deep module encapsulating all pursuit drill mechanics and persistence."""

    def __init__(self, pursuit_root: Union[str, Path]):
        self.root = Path(pursuit_root).resolve()

    def status(self, today: Optional[date] = None, write_ledger: bool = False) -> DrillReport:
        """Derive learner statuses, horizon policy, and rendered ledger."""
        ...

    def rank(self, today: Optional[date] = None) -> RankResult:
        """Order items by urgency, hypercorrection weight, and module interleaving."""
        ...

    def record_attempt(
        self,
        item: str,
        outcome: str,
        kind: str = "execution",
        assist: int = 0,
        confidence: Optional[float] = None,
        ts: Optional[str] = None,
    ) -> Attempt:
        """Append a validated attempt record to attempts.jsonl."""
        ...

    def next_card(
        self,
        outcome: Optional[str] = None,
        item: Optional[str] = None,
        kind: str = "execution",
        assist: int = 0,
        confidence: Optional[float] = None,
        today: Optional[date] = None,
    ) -> tuple[Optional[NextCard], Optional[str]]:
        """Record optional attempt, then return the highest priority card to drill next."""
        ...
```

## 4. Implementation Details (Private)

- **Card Scanning**: Frontmatter regex matching for `item:` and `module:` is private to `PursuitDrill._scan_cards()`.
- **Target Date Resolution**: Reading `PURSUIT.md` for target dates and calculating days remaining is private to `PursuitDrill._horizon_policy()`.
- **Log Serialization**: Reading/writing `attempts.jsonl`, validating enum constraints, and filtering superseded records is private to `PursuitDrill._read_attempts()` and `PursuitDrill._append_attempt()`.
- **Ledger Generation**: Markdown table formatting and status emission is private to `PursuitDrill._render_ledger()`.

## 5. Verification Plan

- **Unit / Integration Suite**: Consolidate `test_drill_inventory.py`, `test_drill_log.py`, `test_drill_policy.py`, `test_drill_render.py`, and `test_drill_next.py` into a unified `test_drill.py`.
- **Verification Command**:
  ```bash
  python3 -m unittest plugins/vault/scripts/tests/test_drill.py
  bin/check-vault
  ```
- **CLI Invariant Check**: Verify that `vault_cli.py drill status --pursuit <path>` and `vault_cli.py drill next --pursuit <path>` produce exact matching JSON payloads.
