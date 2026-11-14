# Spec: Vault Conflict & Linting Engine Deepening

**Status:** approved (post-grill)  
**Date:** 2026-09-14  
**Surface:** `plugins/vault/scripts/lint.py`, `plugins/vault/scripts/vault_cli.py`  
**ADR:** [ADR-0006: Vault Conflict & Linting Engine Deepening](../adr/0006-vault-conflict-engine-deepening.md)

---

## 1. Problem & Motivation

The conflict detection and resolution subsystem currently distributes its work across four modules:
- `conflict_detectors.py` (286 lines): Detects 5 conflict types (expired claims, orphans, dead links, duplicates, terms), but breaks purity by performing disk writes when `auto_fix=True`.
- `conflict_ledger.py` (227 lines): Reconciles detected issues against previous runs, carrying forward history and escalating persistent issues. Uses mutable untyped dictionaries.
- `conflict_render.py` (92 lines): Formats the Markdown dashboard (`conflicts.md`) from raw dictionaries.
- `lint.py` (155 lines): Orchestrates SQLite reads, invokes detectors, updates the ledger, saves JSON, and triggers rendering.

Bouncing between four modules for a single domain operation (knowledge linting) creates maintenance friction. Untyped dictionaries pass between modules, obscuring data contracts and allowing silent schema mutations.

## 2. Invariants

1. **Deterministic offline execution.** All conflict checks run locally without API calls or model dependencies.
2. **Scan scope correctness.** Incremental scans on a single document only update issues they covered; uninspected issues are carried forward untouched. Full scans retire undetected issues.
3. **Escalation protocol.** An issue detected repeatedly (≥3 times) over more than 7 days escalates its severity.
4. **Retention cutoff.** Resolved issues are pruned after 30 days.
5. **Atomic writes.** All updates to `conflicts.json` and `conflicts.md` occur via atomic replace to prevent partial write corruption.

## 3. Public Seam & Interface

All conflict operations collapse behind `plugins/vault/scripts/lint.py`.

```python
@dataclass(frozen=True)
class Issue:
    id: str
    type: str  # "expired_claim" | "orphan_page" | "dead_link" | "duplicate_principle" | "inconsistent_term"
    severity: str  # "low" | "medium" | "high"
    status: str  # "open" | "resolved" | "ignored"
    doc: Optional[str] = None
    doc_a: Optional[str] = None
    doc_b: Optional[str] = None
    description: str = ""
    suggestion: str = ""
    auto_fixed: bool = False
    detected_count: int = 1
    first_detected: Optional[str] = None
    last_detected: Optional[str] = None
    resolved_at: Optional[str] = None
    resolution: Optional[str] = None

@dataclass(frozen=True)
class LintSummary:
    high: int
    medium: int
    low: int
    resolved: int
    ignored: int
    auto_fixed: int
    open_total: int
    total: int

@dataclass(frozen=True)
class LintReport:
    scan_id: str
    scan_time: str
    vault_path: str
    total_docs_scanned: int
    total_principles_scanned: int
    summary: LintSummary
    issues: list[Issue]
    dashboard_path: Optional[Path] = None

    def to_dict(self) -> dict:
        """JSON-serializable representation for vault_cli emit()."""
        ...

def lint_vault(
    vault_path: Union[str, Path],
    auto_fix: bool = False,
    single_doc: Optional[str] = None,
) -> LintReport:
    """Execute complete conflict linting pipeline and persist report and dashboard."""
    ...
```

## 4. Implementation Details (Private)

- **Detection Algorithms**: Private helper functions `_detect_expired_claims`, `_detect_orphans_and_deadlinks`, `_detect_duplicate_principles`, and `_detect_inconsistent_terms` operate internally within `lint.py`.
- **Ledger Lifecycle**: `ScanScope`, `VaultState`, and `_record()` reconcile state internally, operating on immutable `Issue` records.
- **Auto-Fix Rewriting**: Wikilink removal and title casing repairs are encapsulated in `_repair_broken_links()`.
- **Markdown Dashboard**: Rendering `conflicts.md` with active groups and auto-fix indicators is private to `_render_conflict_board()`.

## 5. Verification Plan

- **Unit / Integration Suite**: Consolidate `test_conflict_ledger.py` and lint tests from `test_vault_engine.py` into a unified `test_conflict_engine.py`.
- **Verification Command**:
  ```bash
  python3 -m unittest plugins/vault/scripts/tests/test_conflict_engine.py
  bin/check-vault
  ```
- **CLI Invariant Check**:
  ```bash
  python3 plugins/vault/scripts/vault_cli.py lint --vault /path/to/test-vault --json
  ```
  Assert exit code 0 and identical JSON schema with `summary`, `open_total`, and `issues`.
