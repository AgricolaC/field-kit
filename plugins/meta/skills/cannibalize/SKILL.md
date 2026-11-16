---
name: cannibalize
description: "When harvesting a self-contained mechanism from an external repo without dependencies."
---

# Codebase Cannibalization Recipe

Extract, de-framework, and graft high-value algorithms and primitives from external reference repositories into your own codebase without taking on third-party dependency liabilities or architectural sediment.

## Core Terminology & Principles

- **Cannibalization**: The deliberate extraction of a self-contained algorithm, data structure, or mechanism from a foreign codebase, adapted directly into your system's native idioms.
- **Dependency Liability**: The ambient maintenance tax, supply-chain risk, transitive dependency bloat, and framework lock-in that comes from `npm install` or `pip install` when you only need 50 lines of core logic.
- **De-Frameworking**: Stripping away framework-specific abstractions (React hooks, CLI argument parsers, web servers) to expose the raw algorithmic core.
- **Grafting**: Wiring the de-frameworked logic cleanly behind your system's deep module interface seams (`CONTEXT.md`).
- **Provenance**: Clear attribution of author, source repository, commit SHA, and license in the destination file header.

---

## The 5-Step Cannibalization Algorithm

### Step 1: Isolate in Sandboxed Vendor Scratch
Clone the source repository into an ephemeral scratch location rather than your active workspace.
- Command: `git clone --depth 1 <repo_url> .scratch/vendor/<name>`
- Never clone foreign repositories directly into source trees (`src/`, `plugins/`, `lib/`).
- **Completion Criterion**: Foreign source files are inspectable in `.scratch/vendor/` with zero modifications to the active workspace git status.

### Step 2: Anatomize & Trace Dependencies
Trace the dependency graph of the desired feature backwards to find its minimal self-contained core.
- When the candidate is an external agent skill, plugin, or marketplace, run [`meta:plugin-review`](../plugin-review/SKILL.md) against `.scratch/vendor/<name>` before grafting.
- Identify the **load-bearing core**: the mathematical kernel, state transition machine, regex engine, or data transformation.
- Identify the **framework baggage**: UI component lifecycles, configuration loaders, logging frameworks, and heavy utility libraries (`lodash`, `pydantic`, `express`).
- Check imports: can external calls be replaced with Python/Node standard library primitives (`json`, `crypto`, `TypedArray`, `re`)?
- **Completion Criterion**: An explicit list of load-bearing files/functions identified, with every foreign import mapped to a stdlib or native replacement.

### Step 3: De-Framework & Graft to Seam
Extract the core logic and adapt it to your codebase's architectural idioms and domain glossary.
- Strip external framework decorators, middleware, and wrapper classes.
- Translate foreign naming conventions into your project's ubiquitous domain language (`CONTEXT.md`).
- Design a deep module interface ([`craft:codebase-design`](../../../craft/skills/codebase-design/SKILL.md)): expose a small, robust public surface while encapsulating the extracted mechanics inside private functions.


- **Completion Criterion**: Extracted module exists in destination path, compiles cleanly with zero unapproved external dependencies, and type-checks with zero errors.

### Step 4: Inject Invariants & Safety Hardening
Foreign code was written for someone else's failure modes. Inject your harness's invariants before trusting it:
- **Destination Invariants**: Apply the performance and numeric rules of the destination codebase and language, not the source's (allocation in hot paths, numeric types, error conventions).
- **Safety Invariants**: Enforce fail-closed defaults, timeout cascades, and input validation bounds.
- **Contract Oracles**: Author unit test contracts asserting expected behavior against known fixtures before connecting callers.
- **Completion Criterion**: Test battery passes 100% green against the newly grafted module.

### Step 5: Record Provenance & Purge Scaffold
Maintain copyright hygiene and clean up temporary workspaces:
- Add a provenance header at the top of the grafted file. `meta:plugin-review` reads exactly this shape to check drift from upstream: a box ruled top and bottom with `#` or `//` comment lines (an `<!-- -->` block in Markdown), containing the word VENDORED and these fields:
  ```text
  # ---------------------------------------------------------------
  # VENDORED: adapted from upstream; re-derive rather than patching blindly.
  #   Source:    <repo_url>
  #   Path:      <path/in/upstream/repo>
  #   Commit:    <full sha>  (<date>)
  #   Author:    <author>
  #   License:   <license>
  #   Adapted:   <destination>: <what changed>
  #   Deviation: <N lines>: <why the graft differs from upstream>
  # ---------------------------------------------------------------
  ```
- Remove temporary checkouts: `rm -rf .scratch/vendor/<name>`.
- **Completion Criterion**: Clean git working tree with passing tests, documented provenance, and zero orphaned vendor scratch files.
