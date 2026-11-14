# Playbook: Decompose

Transform monolithic lecture decks, past exam sheets, or problem bundles into atomic units. Distills universal theoretical mechanisms directly into the permanent canonical knowledge base (`20_Concepts/`), while generating applied exam drill cards in `30_Academic Operations/` with clean inward links.

**Reads:** `PURSUIT.md` Section 5 for target paths and knowledge schema, and `references/technique.md` for the 3-Part Derivation Spine every rigorous-backbone section follows. A new concept note declares `mastery-phase` frontmatter.
**Produces:** Applied exam problem units and canonical concepts in `20_Concepts/`, synced to `.understory/srs.sqlite`.

## Core Rules

1. **No chapter monoliths.** Never generate sprawling chapter notes (e.g. `L03 - Learning Theory.md`). Every note = exactly one atomic mechanism.
2. **Strict Canonical Seam:**
   - **Universal Proofs & Invariants** belong in `20_Concepts/<Domain>/<Topic>/` using canonical templates (`structured-proof.md`, `empirical-concept.md`).
   - **Applied Exam Units** belong in `30_Academic Operations/<Course>/Exam Problems/` containing problem statements, rubric point weights, and past exam frequency. They must link inward to `20_Concepts/`.
   - **Every past-exam problem also becomes a problem item**: an `<!-- srs-problem-begin: <Course>::<Slot> -->` block in that note with `**Q:**` (the problem as set) and `**A:**` (the worked solution), with a wikilink to its concept in the question or answer. Without this block the engine cannot schedule the problem or build timed exams from it.
   - Never duplicate theoretical derivations across both folders.
3. **5-Part Maximum Points Framework.** Every applied exam card must include:
   - Formal mathematical definition & notation
   - Conceptual intuition & physical analogy
   - Rigorous backbone (closed proof / derivation / algorithm — zero skipped algebra)
   - Visual evidence only when it earns its place (Mermaid or `visual.md`); never a figure for its own sake
   - Past exam drills & self-test prompts
4. **Permanent Concept Bridging & SRS Compilation:**
   - Every mechanism card must link to a permanent concept in `20_Concepts/`.
   - When a new concept is synthesized in `20_Concepts/`, formulate atomic flashcards using `formulate.md`, then run `python3 .understory/scripts/study_cli.py sync`.
5. **Preview before writing.** Always show a compact batch preview table and wait for user confirmation before emitting files. For concepts the operator needs to own, they write the core explanation in their own words (`tutor.md`).

## Workflow

### 1. Substrate Ingestion & Pursuit Check

- Confirm active `PURSUIT.md` exists. Read Section 5 for target folder and schema.
- Confirm source material is available as text (`.staged.md` or raw markdown).
- If raw PDF is supplied:
  ```bash
  python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" ingest "<path>" -o "<pursuit_dir>/staging"
  ```

**If extraction produces garbage:** report to user, ask for manual paste or alternate source.

### 2. Semantic Mechanism Segmentation

- Isolate discrete mechanisms from the source text.
- Group related sub-questions testing a single mechanism into one unit.
- Split problems covering multiple distinct mechanisms into separate cards.
- Map each mechanism to a candidate concept target in `20_Concepts/<Domain>/<Topic>/`.

**If mechanism boundaries are ambiguous:** present the ambiguous cluster to the user and ask how to split.

### 3. Compact Batch Preview Gate

Display a single-screen preview table summarizing proposed cards:

| # | Item ID | Card Name | Target Path | Points | Concept Target (`20_Concepts/`) |
|---|---|---|---|:---:|---|

Wait for explicit user confirmation (`"Proceed"`) before writing any files.

### 4. Atomic Card Synthesis & Graph Closure

Emit each card using the template in `../references/decompose/atomic-card-template.md`. Verify:
- Authored `item` field in frontmatter matching the preview table.
- Zero skipped steps in derivations.
- Problem statements carry an `srs-problem` block; visual evidence only where it helps.
- Every card links inward to permanent concepts in `20_Concepts/`.
- No `Error Ledger.md` files or links are emitted; operational telemetry links to `.understory/srs.sqlite`.
- If new concept notes were created in `20_Concepts/`, use `formulate.md` for flashcards, then run `python3 .understory/scripts/study_cli.py sync`.

## Completion Checklist
- [ ] Verified active `PURSUIT.md` and target directory.
- [ ] Segmented source into atomic mechanisms (no monoliths).
- [ ] Showed compact preview table and got user confirmation.
- [ ] Emitted cards enforcing the 5-Part Framework, each past-exam problem with an `srs-problem` block.
- [ ] Every card links to permanent concepts in `20_Concepts/`.
- [ ] Ensured new concepts in `20_Concepts/` have MIP cards synced to `.understory/srs.sqlite`.
