# PRD: Catholic & Invariant Skill Authoring Engine (`meta:writing-skills`)

**Feature**: Universal Source-to-Skill Router & Ingestion Engine  
**Target Path**: `docs/prd/catholic-writing-skills-engine.md`  
**Status**: Approved per Architecture Grill  

---

## 1. Problem Statement & Motivation

Currently, `field-kit` has fragmented skill authoring and ingestion pathways:
1. `plugins/meta/skills/writing-skills` handles TDD-driven process discipline skills from pure intent, but has no structured pipeline for literature, specs, external codebases, session traces, or skill merging.
2. `plugins/ingest/skills/book-to-skill` handles books and PDFs, but is trapped in a dedicated 1-skill plugin (`plugins/ingest/`), violates progressive disclosure by inlining 130+ lines of raw templates in `SKILL.md` (392 lines total), lacks automated eval fixtures, and has no formal connection to `writing-skills`.
3. There is no unified protocol for merging multiple skills covering the same domain (e.g., consolidating multiple books on one subject into a single deep module).
4. Media extraction (`extract_media.py`) is tightly coupled to `plugins/ingest/`, forcing `plugins/vault` to reach across plugin boundaries to import extraction routines.

This PRD unifies all skill authoring, ingestion, and maintenance under a single, **catholic** (universal across all source modalities) and **invariant** (strictly bounded by deterministic gates and negative contracts) engine in [`plugins/meta/skills/writing-skills`](file:///Users/berkcalisir/dev/field-kit/plugins/meta/skills/writing-skills/SKILL.md).

---

## 2. Personas & User Journeys

1. **The Tool/Skill Author**: Starting from an unhandled failure or new capability, wants to author a lean, tested skill without bloating system prompts or writing preachy excuse tables.
2. **The Knowledge Ingestor**: Starting from a PDF, book, or technical paper, wants to extract operational decision frameworks into `plugins/shelf/` using zero-token local extraction and REPL slicing.
3. **The Architecture Maintainer**: Starting with 2+ overlapping skills on the same subject, wants to consolidate them into a single high-cohesion Topology C skill without breaking link paths or losing domain invariants.
4. **The Codebase Harvester**: Starting from an external GitHub repo, wants to extract an algorithmic kernel and wrap it as a skill without taking on third-party dependencies.

---

## 3. Scope & Boundaries

### In Scope:
- **Universal Source-to-Skill Router**: Single entrypoint in `meta:writing-skills` routing across 6 Source Modalities:
  1. *Pure Intent (Void)*: Red-Green TDD baseline runs.
  2. *Long-Form Literature*: PDF/EPUB/monographs via `bin/extract-media` + REPL slicing + Topology C.
  3. *External Codebases*: Sandboxed git checkout, de-frameworking, deep module seams (`meta:cannibalize`).
  4. *Technical Specs & RFCs*: OpenAPI/W3C schema contracts, flag matrices, positive schemas.
  5. *Session Traces & Incidents*: Post-mortem error analysis, transcript pruning, invariant injection.
  6. *Multi-Skill Consolidation*: Semantic reconciliation protocol, glossary union, relative link preservation.
- **SOTA Editing & Benchmarking Protocols**: Grafting Anthropic's parallel baseline subagent spawning, transcript pruning, repeated script extraction, and trigger query optimization.
- **Source Hygiene**: Grafting Hermes Agent's untrusted data handling, bidi/invisible character stripping, and prompt injection defenses.
- **Workbench Extractor Promotion**: Moving `extract_media.py` to `bin/extract-media` and `bin/lib/extract_media.py`.
- **Shelf Catalog Relocation**: Moving `reading-list.md` to `plugins/shelf/reading-list.md`.
- **Plugin Ingest Retirement**: Deleting `plugins/ingest` and removing it from `.claude-plugin/marketplace.json`.
- **Deterministic CI Gates**: Extending `bin/check-provenance` to enforce Topology C constraints ($\le 150$ lines on root `SKILL.md`, `disable-model-invocation: true`, link integrity).

### Out of Scope:
- Standalone Python AST generator `merge_skills.py` (shelved per Architecture Grill: semantic synthesis handled by LLM; integrity verified by `bin/check-provenance`).
- Backward compatibility alias shim for `/book-to-skill` (hard break per user directive).

---

## 4. The 5 Universal Invariants

Every skill created or modified under `writing-skills` MUST satisfy:

1. **The Anti-Excuse Invariant**:
   Zero `| Excuse | Reality |` lecturing tables. Failures are bounded by mechanical scripts in `scripts/` or `bin/`, 1–3 line negative invariants, or positive template schemas.
2. **The Progressive Disclosure Invariant (Topology C Ceiling)**:
   Root `SKILL.md` must be $\le 150$ lines. Sibling deep-dives live in `references/`, recipes in `patterns.md`, judgment rules in `cheatsheet.md`, and canonical terms in `glossary.md`.
3. **The Differentiated Eval Invariant (Eugene Yan)**:
   - Technical/Code skills must supply automated test fixtures or validation contracts.
   - Conceptual/Process skills must supply an adversarial test prompt (a concrete trade-off challenge proving the model picks the author's non-intuitive rule).
4. **The Quarantine-by-Default Invariant**:
   Newly synthesized literature or experimental skills land in `plugins/shelf/skills/<slug>/` with `disable-model-invocation: true`. They cost **0 context tokens** until explicitly invoked with `/<slug>` or promoted via `git mv`.
5. **Deterministic Structural CI Gate**:
   Verified by `bin/check-provenance`, asserting:
   - Frontmatter provenance (`mode`, `source`, `grounded`).
   - Line ceiling ($\le 150$ lines on root `SKILL.md`).
   - Zero broken relative markdown links.

---

## 5. Domain Glossary & Anti-Synonyms

- **Source-to-Skill**: The universal pipeline compiling any external artifact (book, repo, spec, trace, idea) into an Agent Skill. _Avoid_: book-to-skill, prompt-generator.
- **Topology A (Capability Primitive)**: Procedural wrapper around a deterministic CLI or script in `scripts/`.
- **Topology B (Process Discipline)**: Structured cognitive workflow enforcing non-negotiable reasoning constraints (e.g., TDD, code review).
- **Topology C (Deep Module)**: Progressive disclosure system (root `SKILL.md` router $\le 150$ lines + `cheatsheet.md` + `patterns.md` + `glossary.md` + `references/`).
- **Shelf**: The quarantine directory (`plugins/shelf/`) where dormant, explicit-only skills sit at zero startup token cost.

---

## 6. Functional Acceptance Criteria

- [ ] `bin/extract-media` exists as an executable workbench CLI, with unit tests in `bin/lib/tests/test_extract_media.py` passing 100%.
- [ ] `plugins/vault/scripts/vault_staging.py` and its test battery import and invoke extraction cleanly with zero references to `plugins/ingest`.
- [ ] `plugins/shelf/reading-list.md` exists as the self-documenting catalog of the shelf.
- [ ] `plugins/ingest/` is completely removed from the filesystem and `marketplace.json` resolves 18 valid plugins.
- [ ] `bin/check-provenance` verifies all text-derived skills for:
  - Valid YAML provenance (`mode`, `grounded`, `source`).
  - Root `SKILL.md` $\le 150$ lines.
  - Presence of `disable-model-invocation: true` on shelf skills.
  - 100% resolvable relative Markdown links.
- [ ] `plugins/meta/skills/writing-skills/SKILL.md` is $\le 150$ lines and routes across the 6 Source Modalities.
- [ ] All 10 modular references exist under `plugins/meta/skills/writing-skills/references/`:
  - `skill-anatomy.md`, `context-economics.md`, `pipeline-intent.md`, `pipeline-literature.md`, `pipeline-codebase.md`, `pipeline-specs.md`, `pipeline-trace.md`, `pipeline-merge.md`, `editing-and-refactoring.md`, `eval-and-benchmarking.md`, `source-hygiene.md`, `topology-c-templates.md`.
- [ ] All repository validation suites pass cleanly:
  - `bin/check-manifests` (18 plugins)
  - `bin/check-provenance` (19 text-derived skills)
  - `bin/check-agent-rules`
  - `bin/sync-vault-scripts --check`
  - `bin/check-vault`
