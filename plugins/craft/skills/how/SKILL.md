---
name: how
description: "Trace subsystem architecture, runtime flow, module ownership, and placement."
---

# How

Explore the codebase to build an accurate mental model of an existing subsystem, trace a runtime call chain, or evaluate architectural placement ("where should this live?", "which module owns this?").

Produce senior-engineer onboarding explanations: structured, grounded in file pointers, and focused on data flow rather than narrating line-by-line syntax.

---

## Modes

1. **Explain (Default)**: Explore files, trace the call chain from entry point to persistence/effect, and map the subsystem.
2. **Placement & Ownership**: Evaluate where a new capability should live, which seam owns it, and whether a proposed layer boundary is sound under `craft:codebase-design`.

---

## Operating Protocol

### 0. Check Cached CodeKB Snapshot
- Run `fk-run craft skills/how/scripts/codekb` to read the fingerprint-cached `tree-map.md` (languages, manifests, entrypoints, verify commands) in `$XDG_CACHE_HOME/field-kit/codekb/` without modifying the target repository.
- If cached `arch-notes.md` exists, check `fk-run craft skills/how/scripts/codekb --read-notes` (flags `[stale: ...]` whenever `HEAD` has moved). To persist concise architecture notes (<= 148 lines) for reuse, pipe them to `fk-run craft skills/how/scripts/codekb --write-notes`.

### 1. Identify the Entry Seam
- Locate the public interface or trigger: CLI entrypoint, API route, event subscriber, or UI hook.
- Glob for candidate directories and grep for primary domain interfaces.

### 2. Trace the Execution Flow
Follow the data and control flow without hand-waving intermediate steps:
1. **Entry**: Where user input or external events cross into the system.
2. **Validation & Normalization**: Where boundary data is parsed into trusted internal types.
3. **Core Business Logic**: The state machine, domain model, or algorithm execution.
4. **Side Effects & Persistence**: Database writes, network calls, or message emissions.

### 3. Evaluate Module Ownership (Placement Questions)
When answering "where should this live?":
- Check **Locality**: Will this change concentrate knowledge in one place or scatter it across callers?
- Check **Depth**: Does placing it here hide complexity behind a simple interface, or create a pass-through middleman?
- Check **Dependency Inversion**: Are high-level domain policies kept pure from low-level infrastructure adapters?

---

## Output Format

Present the explanation using this structure:

### Subsystem Overview
A concise, two-sentence summary of what this subsystem does and why it exists.

### Key Concepts & Data Shapes
The primary models, state structures, or interfaces that define the domain.

### Runtime Flow
Step-by-step numbered trace through the call chain, with exact file and symbol references:
1. `entrypoint.ts:handleRequest()` receives the payload.
2. `validator.ts:validatePayload()` parses types.
3. `service.ts:process()` executes the core business logic.

### Where Things Live
- `src/domain/`: Pure business entities and rules.
- `src/adapters/`: Database, API, and network integrations.
- `src/entrypoints/`: Routes and CLI commands.

### Gotchas & Non-Obvious Mechanics
Edge cases, ordering constraints, cache invalidation rules, or concurrency locks that a new engineer would miss.
