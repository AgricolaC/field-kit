# Spec: Unified Marketplace & Skill Inventory Engine

**Status:** approved (post-grill)  
**Date:** 2026-09-14  
**Surface:** `plugins/core/scripts/lib/marketplace.py`, `plugins/core/skills/flow/scripts/inventory`, `bin/check-*`  
**ADR:** [ADR-0007: Unified Marketplace & Skill Inventory Engine](../adr/0007-marketplace-inventory-engine.md)

---

## 1. Problem & Motivation

`plugins/core/skills/flow/scripts/inventory` inspects the repository's marketplace structure, installed plugins, enabled/disabled state, and skill attention costs. Because it was authored as an executable file with no file extension, consumers outside `flow` cannot use `import inventory`.

Consequently:
1. `bin/check-routable`, `bin/check-evals`, and `bin/check-reachable` each include an identical 15-line boilerplate function using `importlib.machinery.SourceFileLoader` to load `inventory` into `sys.modules`.
2. `plugins/meta/skills/onboard/scripts/profile` duplicates frontmatter regex parsing, settings file discovery, and attention cost calculations (`costs()`).

This duplication fragments knowledge of marketplace mechanics and creates brittle dynamic loader dependencies.

## 2. Invariants

1. **Deterministic discovery from any working directory.** `Marketplace.discover()` traverses upward to locate the repository root or `.claude-plugin/marketplace.json`.
2. **Settings precedence order.** Enabled plugins are resolved across settings files from lowest to highest precedence:
   - `~/.claude/settings.json`
   - `<cwd>/.claude/settings.json`
   - `<cwd>/.claude/settings.local.json`
3. **Lossless frontmatter parsing.** Frontmatter keys (`name`, `description`, `disable-model-invocation`, `router-exempt`) are extracted deterministically without YAML dependencies.
4. **CLI backwards compatibility.** Running `plugins/core/skills/flow/scripts/inventory` with `--full`, `--plugin`, or `--cost` outputs byte-compatible text.

## 3. Public Seam & Interface

The new deep module lives at `plugins/core/scripts/lib/marketplace.py`.

```python
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

@dataclass(frozen=True)
class Skill:
    name: str
    plugin: str
    path: Path
    description: str
    deferred: bool
    router_exempt: Optional[str] = None

@dataclass(frozen=True)
class Plugin:
    name: str
    source_dir: Path
    enabled: bool
    skills: List[Skill]

@dataclass(frozen=True)
class CostReport:
    total_plugins: int
    enabled_plugins: int
    total_skills: int
    always_on_skills: int
    always_on_chars: int
    estimated_tokens: int

class Marketplace:
    """Authoritative domain module for field-kit marketplace inspection."""

    @classmethod
    def discover(cls, root: Optional[Path] = None) -> "Marketplace":
        """Locate marketplace root and instantiate populated Marketplace."""
        ...

    def skills(self, include_deferred: bool = True) -> List[Skill]:
        """Return all discovered skills across plugins."""
        ...

    def plugins(self) -> List[Plugin]:
        """Return all discovered plugins with enabled status."""
        ...

    def is_enabled(self, plugin_name: str) -> bool:
        """Check if a plugin is currently enabled under settings precedence."""
        ...

    def cost_summary(self) -> CostReport:
        """Compute attention costs and description token overhead."""
        ...
```

## 4. Implementation Details

- **Module Location**: `plugins/core/scripts/lib/marketplace.py`.
- **CLI Script Refactor**: `plugins/core/skills/flow/scripts/inventory` shrinks to:
  ```python
  #!/usr/bin/env python3
  import sys
  from pathlib import Path
  sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts" / "lib"))
  from marketplace import Marketplace
  # CLI formatting logic (<30 lines)
  ```
- **Bin Checkers Refactor**:
  `bin/check-routable`, `bin/check-evals`, and `bin/check-reachable` replace their `SourceFileLoader` blocks with:
  ```python
  sys.path.insert(0, str(ROOT / "plugins" / "core" / "scripts" / "lib"))
  from marketplace import Marketplace
  ```
- **Profile Refactor**: `plugins/meta/skills/onboard/scripts/profile` delegates frontmatter parsing and cost calculations to `Marketplace`.

## 5. Verification Plan

- **Unit Test Suite**: Create `plugins/core/scripts/lib/test_marketplace.py` verifying:
  - Discovery across mock directory trees.
  - Settings precedence override behavior.
  - Frontmatter extraction edge cases.
- **Verification Commands**:
  ```bash
  python3 plugins/core/scripts/lib/test_marketplace.py
  bin/check-manifests
  bin/check-routable
  bin/check-reachable
  bin/check-evals
  ```
