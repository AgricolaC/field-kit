# 0025 — Deterministic Harness Gates and Lean Invariant Contracts Over Prompt Persuasion

**Status:** Accepted

## Context

An architectural audit of skills across `core`, `craft`, `vault`, and `meta` (following an adversarial comparison with frontier reasoning models such as Claude 3.7 Sonnet, Opus 4.5, and GPT-4o/o3) exposed a pervasive legacy antipattern in `field-kit`: **Prompt Persuasion and Anthropomorphic Lecturing**.

In early agent generations (2023–2024), agents frequently evaded tedious tasks, requiring verbose "Anti-Rationalization Tables", "Excuse vs. Reality" rebuttals, and tone policing (*"Never say 'Done!' before verifying"*). 

In late 2025/2026 frontier models, this strategy introduces severe systemic pathologies:
1. **The Pink Elephant Priming Effect:** Reading negative excuses (*"Do not think 'Tests passed earlier'"*) primes the model's attention window with the failure mode itself.
2. **Context Dilution:** Compound skill loading (e.g., `flow` → `finishing-a-development-branch` → `verification-before-completion`) injects hundreds of lines of psychological preaching into every turn, causing cache eviction and attention dilution.
3. **Procedural Masking (Shell in Markdown):** Complex bash workflows (such as git environment detection and worktree cleanup) were implemented as natural language prompt instructions rather than deterministic CLI scripts.
4. **Linter Duplication:** Formatting and syntax constraints that can be verified in milliseconds by AST parsers (Biome, ESLint, Python AST) were redundantly lectured in English prose.

## Decision Drivers

- **Attention is the budget:** Keep prompts and skills lean, dense, and non-distracting.
- **Fail-closed determinism:** Enforce boundaries through code exit codes, linters, and harness gates rather than conversational persuasion.
- **Preservation of architectural rigor:** Maintain strict adherence to TDD, verification before completion, and minimum information principles without paying a psychological lecturing tax.
- **Clean seam separation:** Differentiate what belongs in deterministic scripts (0 LLM tokens) vs. what belongs in on-demand skill context (semantic reasoning and private domain invariants).

## Considered Options

### 1. Structural Enforcement Mechanism
- **Option A (Status Quo):** Continue authoring anti-rationalization tables and verbose psychological counters in `SKILL.md` files.
- **Option B (Pure Conversational / Avenox):** Strip all skills to 5-line briefs and rely on unconstrained ad-hoc conversational alignment. (Rejected: Destroys repeatable engineering and multi-agent harnesses).
- **Option C (Chosen):** The Tri-Layer Architecture:
  1. *Hard Determinism (0 Tokens):* Extract procedural workflows into CLI utilities (`bin/finish-branch`, `bin/worktree-new`) and AST linters.
  2. *Negative Invariants & Seams (10–30 Lines):* Specify hard boundaries and file routing without persuasive essays.
  3. *Semantic Protocols (30–60 Lines):* Retain on-demand reasoning guides (e.g., Socratic scaffolding, Lamport proofs, deep interface design) free of rationalization tables.

## Decision

1. **Retire Anti-Rationalization & Excuse Tables:** Strip all psychological excuse-counter tables from `craft:tdd`, `core:verification-before-completion`, `craft:research`, `core:brainstorming`, and `vault:formulate-srs`. Replace them with algorithmic 3-to-4 step procedural state machines.
2. **Extract Procedural Bash Workflows to `bin/`:**
   - Extract `core:finishing-a-development-branch` into `bin/finish-branch`.
   - Extract `core:using-git-worktrees` into `bin/worktree-new`.
   - Shrink both skills to lean CLI wrappers (<15 lines).
3. **Streamline `core:brainstorming`:** Retain `<HARD-GATE>`, Rapid Gut Calibration, the Three Paths (Spike, Bounded, Architectural), and `docs/intent/`. Purge the 40-line Red Flags table. Move the Visual Companion guide into `references/visual-companion.md`.
4. **Update Doctrinal Standards:**
   - Codify Invariant 6 in `learnings.md`: *"Deterministic enforcement over prompt persuasion."*
   - Update `meta:writing-skills` to formally forbid writing natural language persuasion tables for constraints that can be checked by tools, compilers, or exit codes.

## Consequences

**Positive:**
- Cuts prompt token overhead by 40–50% across `core`, `craft`, and `vault` workflows.
- Eliminates attention steering towards negative behaviors (mitigating the Pink Elephant effect).
- Replaces fallible prompt suggestions with bulletproof CLI scripts and deterministic exit codes.
- Makes skills significantly easier to maintain and test.

**Negative:**
- Requires writing and maintaining dedicated CLI helper scripts in `bin/` for workflows previously described solely in Markdown.
