# PRD — book-to-skill Re-Cannibalization

**Feature**: High-Fidelity `book-to-skill` Ingest Transformer & Shelf Integration  
**Target Path**: `docs/prd/book-to-skill-cannibalization.md`  
**Status**: Draft for Operator Approval  
**Source Provenance**: Derived from [virgiliojr94/book-to-skill](https://github.com/virgiliojr94/book-to-skill) (commit `01f8a74` / `master`)

---

## 1. Problem Statement & Context

In [ADR 0002](file:///Users/berkcalisir/dev/field-kit/docs/adr/0002-modular-ingestion-framework.md), `field-kit` introduced `plugins/ingest` to decouple mechanical media extraction from semantic skill synthesis. However, the initial cannibalization of `virgiliojr94/book-to-skill` compressed an 817-line operational protocol into a 72-line prompt stub. 

This severe over-pruning introduced critical failure modes:
1. **Context Window Exhaustion:** Large technical books (50k–200k+ tokens) are dumped into context in a single read, causing token waste, context compaction, or session truncation.
2. **Missing Artifact Topology:** Stripped out the original's 3 reasoning companion artifacts (`cheatsheet.md`, `patterns.md`, `glossary.md`), leaving only arbitrary, unformatted notes.
3. **No Progressive Chapter Schemas:** Replaced strict, worked-example-driven chapter templates with vague guidance.
4. **Scrambled Code & Tables:** Lack of technical mode or Docling integration causes `pdftotext` to scramble multi-column tables and code snippets.
5. **Router Attention Bloat:** Generating skills without router guards risks polluting global prompt budgets.

This PRD specifies a **disciplined re-cannibalization**: extracting the load-bearing algorithmic core and synthesis protocol of `virgiliojr94/book-to-skill`, adapting it directly to `field-kit` idioms, and placing generated skills into `plugins/shelf` with explicit invocation.

---

## 2. In Scope vs. Non-Goals

### In Scope
- **Grafted Extractor Ladder:** Enhance `plugins/ingest/scripts/extract_media.py` with:
  - Unicode sanitization (stripping bidi overrides, control characters, soft hyphens).
  - Structured `metadata.json` generation (word count, estimated tokens, chapter heading offsets).
  - Progressive enhancement: auto-detect and use `docling` if available for `BOOK_TYPE=technical`; fall back cleanly to `pdftotext -layout` and `pandoc`.
- **REPL-Style Bounded Extraction:** Instruction protocol using `grep` and `sed` to query `staged.md` by line ranges for books $> 50\text{k}$ tokens, avoiding full-document context dumps.
- **Adaptive Depth & Purpose Calibration:** Calibration step setting `DEPTH=reference` (800–1,200 tokens/chapter) or `DEPTH=study` (1,200–3,000 tokens/chapter with mandatory worked examples).
- **Topology C Artifact Suite:** Output structure landing in `plugins/shelf/skills/<slug>/`:
  - Root `SKILL.md` (<150 lines, router, trigger table, core mental models).
  - `cheatsheet.md` (decision rules, trees, trade-off matrices, numeric thresholds).
  - `patterns.md` (concrete implementation procedures and techniques).
  - `glossary.md` (canonical terms and author definitions).
  - `references/ch<NN>-<slug>.md` (individual chapter deep-dives).
- **Shelf Lifecycle & Guard:** Generated skills default to `disable-model-invocation: true` and carry standard `field-kit` provenance headers.

### Non-Goals
- **No Third-Party Python Package Dependencies:** We will not vendor upstream's multi-module `book_to_skill` Python package or mandate `pip install docling`.
- **No Upstream Foreign Host Plumbing:** Strip all GitHub Copilot CLI, Amp, and Hermes Agent symlink workarounds.
- **No GitHub Publishing Automation:** Exclude `gh repo create` / `npx skills add` publishing flows; all work stays local to the workbench.
- **No Hardcoded Flow Coupling:** `core:flow` will not be modified or hardwired to individual books. Ingested books remain on the shelf until explicitly reached for.

---

## 3. Domain Language & Invariants

Aligned with [`CONTEXT.md`](file:///Users/berkcalisir/dev/field-kit/CONTEXT.md) and [`plugins/shelf/README.md`](file:///Users/berkcalisir/dev/field-kit/plugins/shelf/README.md):

* **Staged Ingest**: Normalized intermediate Markdown in `.scratch/ingest/<stem>/staged.md` and accompanying `metadata.json`.
* **REPL Slicing**: Querying staged documents via shell filters (`grep`, `sed`, bounded file views) to bound token spend.
* **Shelved Skill**: A fully functional skill resting in `plugins/shelf/skills/<slug>/` with `disable-model-invocation: true`, costing zero router tokens until moved to an active plugin.
* **Invariant 1 (Context Protection)**: Never issue an unbounded read on a staged ingest file larger than 50,000 tokens.
* **Invariant 2 (Shelf Hygiene)**: All synthesized book skills must include a provenance header and a one-line explanation of what it does and what session would cause it to leave the shelf.
* **Invariant 3 (Fail-Closed Extraction)**: If a requested extraction tool fails or is missing, fail closed with clear installation commands rather than producing empty staged files.

---

## 4. Architectural Specification

### 4.1 Extractor Ladder Pipeline (`plugins/ingest/scripts/extract_media.py`)

```
Source Media (PDF/EPUB/DOCX/MD)
         │
         ▼
[extract_media.py]
  ├── Mode Check (technical vs. text)
  ├── Extractor Ladder:
  │     ├── PDF (Technical): docling (if available) ──fallback──> pdftotext -layout
  │     ├── PDF (Text): pdftotext -layout ──fallback──> pypdf
  │     └── EPUB/DOCX/HTML: pandoc
  ├── Unicode & Sanitization Scrub (strip bidi, invisible chars, page artifacts)
  └── Output Generation:
        ├── .scratch/ingest/<stem>/staged.md (normalized anchored markdown)
        └── .scratch/ingest/<stem>/metadata.json (token estimate, word count, chapter map)
```

`metadata.json` schema:
```json
{
  "source": "/path/to/book.pdf",
  "stem": "book_stem",
  "format": "pdf",
  "word_count": 84200,
  "estimated_tokens": 109460,
  "chapter_markers": [
    {"title": "Chapter 1: Reliable, Scalable, and Maintainable Applications", "line": 420},
    {"title": "Chapter 2: Data Models and Query Languages", "line": 1850}
  ],
  "extracted_at": "2026-09-14T08:00:00Z"
}
```

---

### 4.2 Semantic Synthesis Protocol (`plugins/ingest/skills/book-to-skill/SKILL.md`)

The updated `SKILL.md` will contain the following phased protocol:

#### Step 0: Input & Mode Detection
- Parse input path and optional `<slug>`.
- If missing, emit usage hint and halt.

#### Step 1: Content Calibration (Technical vs. Text)
- Ask operator whether source is **Technical** (code, tables, math) or **Text-Heavy** (prose, conceptual).
- If Technical and Docling is available, trigger Docling; otherwise use `pdftotext -layout`.

#### Step 2: Mechanical Staging & Pre-flight Cost Report
- Execute `extract_media.py`.
- Read `metadata.json`. Present pre-flight estimate:
  - Source pages, word count, estimated tokens.
  - Anticipated output tokens across `SKILL.md`, `references/`, `cheatsheet.md`, `patterns.md`, `glossary.md`.
  - Pause for human confirmation before token burn.

#### Step 3: Structural Taxonomy (REPL Slicing)
- On files $>50\text{k}$ tokens, read TOC and chapter boundaries via `grep -n -E "^\s*(Chapter|CHAPTER|PART)"` or line-bounded slices.
- Produce **Analysis Report**:
  - Core Frameworks & Trigger Conditions
  - Non-Negotiable Principles & Invariants
  - Anti-Patterns & Smells
  - Chapter Map table
- Stop for operator confirmation.

#### Step 4: Purpose & Depth Calibration
- Inquire operator's primary use case:
  - Reference lookup $\rightarrow$ `DEPTH=reference` (800–1,200 tokens/chapter; lean, no worked examples).
  - Active study / execution $\rightarrow$ `DEPTH=study` (1,200–3,000 tokens/chapter; mandatory worked examples, step-by-step procedures).

#### Step 5: Directory & Artifact Synthesis (Topology C)
Synthesize into `plugins/shelf/skills/<slug>/`:

```
plugins/shelf/skills/<slug>/
├── SKILL.md                 <-- Root router (<150 lines), triggers, mental models
├── cheatsheet.md            <-- Decision rules, trees, trade-offs, numeric thresholds
├── patterns.md              <-- Concrete techniques, step-by-step procedures
├── glossary.md              <-- Canonical terms & exact definitions
└── references/
    ├── ch01-<slug>.md       <-- Chapter deep-dives (formatted per chapter template)
    └── ch02-<slug>.md
```

#### Step 6: Validation & Shelf Check
- Run frontmatter validation ensuring `disable-model-invocation: true` is set.
- Check that all links in `SKILL.md` resolve to existing reference files.
- Run `bin/check-manifests`.
- Present completion summary and explain how to promote the skill (`git mv plugins/shelf/skills/<slug> plugins/<dest>/skills/<slug>`).

---

## 6. Checkable Acceptance Criteria

- [ ] `plugins/ingest/scripts/extract_media.py` generates both `staged.md` and `metadata.json` with chapter marker line numbers and token estimates.
- [ ] Unicode sanitization removes bidi override characters, soft hyphens, and page-break debris without mangling code syntax.
- [ ] If `docling` is installed, `--mode technical` uses it; if missing, falls back cleanly to `pdftotext -layout` without crashing.
- [ ] `plugins/ingest/skills/book-to-skill/SKILL.md` contains the full 5-stage protocol including REPL slicing instructions for files $>50\text{k}$ tokens.
- [ ] Synthesized skills strictly conform to Topology C (`SKILL.md`, `cheatsheet.md`, `patterns.md`, `glossary.md`, `references/ch<NN>-*.md`).
- [ ] All synthesized skills default to `plugins/shelf/skills/<slug>/` with `disable-model-invocation: true`.
- [ ] `bin/check-manifests` and `bin/check-agent-rules` pass with zero warnings or errors.
