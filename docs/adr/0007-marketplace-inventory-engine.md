# 0007 — Unified Marketplace & Skill Inventory Engine

**Status:** Accepted

## Context

Marketplace discovery and skill introspection logic currently resides inside `plugins/core/skills/flow/scripts/inventory`, an executable script with no `.py` file extension. Because Python cannot cleanly import files lacking a `.py` extension, three separate repository verification scripts (`bin/check-routable`, `bin/check-evals`, `bin/check-reachable`) copy-paste an identical 15-line dynamic import hack using `importlib.machinery.SourceFileLoader`. Furthermore, `plugins/meta/skills/onboard/scripts/profile` re-implements YAML frontmatter extraction, settings precedence parsing, and token cost computation from scratch to avoid dealing with the dynamic import.

## Decision Drivers

- Zero code duplication: one canonical implementation for reading plugin manifests, enabled settings, and frontmatter metadata.
- Standard Python modularity: eliminate `SourceFileLoader` dynamic loading workarounds across `bin/` tools.
- High leverage: verification scripts should be concise, declarative checks over a deep domain model (`Marketplace`).
- Preserve plugin encapsulation: core reflection logic lives in `plugins/core` alongside the `flow` router.

## Considered Options

| Option | Pros | Cons |
|---|---|---|
| **Option A (Library in core: `plugins/core/scripts/lib/marketplace.py`)** | Clean importable library inside `plugins/core`; `inventory` becomes a thin CLI client; `bin/check-*` scripts import cleanly via standard path additions. | Adds a small `lib/` directory in `plugins/core/scripts/`. |
| **Option B (Top-level repository package: `scripts/lib/marketplace.py`)** | Direct import from repo root without plugin-relative paths. | Breaks the convention that `plugins/core` owns the router and skill discovery mechanisms. |
| **Option C (Rename `inventory` to `inventory.py` with symlink)** | Minimal file changes. | Script remains a procedural CLI rather than a deep queryable domain model. |

## Decision

**Chosen: Option A** — Create an importable deep module at `plugins/core/scripts/lib/marketplace.py` defining the `Marketplace` domain class and `Skill` value object. The existing `plugins/core/skills/flow/scripts/inventory` script becomes a thin CLI wrapper (under 30 lines) that invokes `Marketplace.discover()` and formats terminal output. `bin/check-routable`, `bin/check-evals`, `bin/check-reachable`, and `plugins/meta/skills/onboard/scripts/profile` import `Marketplace` directly.

## Consequences

**Positive:**
- Locality: plugin manifest discovery, settings precedence (`.claude/settings*.json`), frontmatter parsing, and session cost calculation reside in one authoritative module.
- Leverage: eliminates ~60 lines of duplicate `SourceFileLoader` code across three `bin/` scripts.
- Deletes duplicate regex and cost arithmetic inside `meta:profile`.
- Enables fast, in-memory unit testing of marketplace queries without executing subprocesses.

**Negative:**
- `bin/check-*` scripts must ensure `plugins/core/scripts/lib` is in `sys.path`.

**Neutral:**
- `plugins/core/skills/flow/scripts/inventory` retains its exact CLI flags (`--full`, `--plugin`, `--cost`) and stdout formatting.
