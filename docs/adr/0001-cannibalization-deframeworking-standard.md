# 0001 — De-Frameworking Standard for Codebase Cannibalization

**Status:** Accepted

## Context

Foreign skills and tools discovered in community ecosystems often bundle heavy framework baggage, multi-file CLI scaffolding, and redundant dependencies (e.g. specialized parsers, complex config schemas, external APIs). Wholesale vendoring or copying these foreign directory trees into `field-kit` introduces architectural sediment, dependency liability, and maintenance overhead, violating `CONTEXT.md`.

## Decision Drivers

- Zero ambient maintenance tax and supply-chain risk.
- High-signal agent instructions with progressive disclosure.
- Eliminating duplicate parsers and runtime dependencies.

## Considered Options

| Option | Pros | Cons |
|---|---|---|
| **Option A (Ruthless de-frameworking)** | Zero external dependencies, clean native interfaces, minimal code to maintain. | Requires manual extraction and understanding of load-bearing logic. |
| **Option B (Selective vendoring)** | Fast to import, retains upstream CLI features. | High token overhead, stale dependencies, violates `CONTEXT.md`. |
| **Option C (Instruction-only distillation)** | Zero executable code, pure markdown. | Loses deterministic helper scripts where code is genuinely useful. |

## Decision

**Chosen: Option A** — Every cannibalized skill must be stripped down to its load-bearing algorithmic core or instruction recipe, purging all foreign scaffolding, unapproved dependencies, and framework wrappers.

## Consequences

**Positive:**
- `field-kit` remains lightweight and zero-bloat.
- Skills communicate via standard `field-kit` conventions and native tools.

**Negative:**
- Cannibalization requires upfront engineering effort to anatomize and adapt foreign code.

**Neutral:**
- Upstream updates cannot be pulled with a simple `git pull`; updates must be re-cannibalized.
