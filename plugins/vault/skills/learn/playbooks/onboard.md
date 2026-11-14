# Playbook: Onboard

Bootstrap a new pursuit by extracting facts from existing material, grilling the human for strategic decisions, and stamping a declarative `PURSUIT.md` contract anchored to the canonical knowledge base in `20_Concepts/` and operational telemetry in `.understory/srs.sqlite`.

**Produces:** `PURSUIT.md`, consumed by `decompose.md`, `grill.md`, and the study engine.

## Workflow

### 1. Discovery & Naming

- Propose 2–3 filesystem-safe canonical names (e.g. `PoliTO-DSML-2026`, `Thesis-Deep-Active-Inference`).
- Ask: *"Are there existing syllabus notes, guidelines, past exams, or PDFs to cannibalize?"*
- Check the target directory for uningested `.pdf` or raw documents.

**If no files exist:** proceed directly to Phase 3 grilling with expanded administrative questions.

### 2. Silent Fact Pre-Scan

Extract facts from provided material *before asking any questions*. Facts are the agent's job; decisions are the human's.

- If raw PDFs are provided, run the zero-token parser:
  ```bash
  python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" ingest "<path>" -o "<pursuit_dir>/staging"
  ```
- Scan for: CFU, dates, exam duration, question counts, penalties, required environments.

**If PDF extraction fails:** report the error, ask the human to paste or summarize the key facts manually.

### 3. Strategic Grilling

Present a single batched questionnaire covering **only strategic gaps not answered by the documents**. Every question must include a recommendation.

Questions to cover:
1. **Target Outcome & Cutoff** — target benchmark, evaluation criteria.
2. **Evaluator Quirks & Trap Archetypes** — pet topics, trick questions, unwritten demands.
3. **Modality Breakdown** — how is the evaluation partitioned? Written, oral, coding lab, project, interview? Detail each track's physics.

*If no documents existed in Phase 2, also confirm administrative stakes and syllabus bounds here.*

### 4. Stamp PURSUIT.md

Generate `<pursuit_root>/PURSUIT.md` using the template in `../references/onboard/pursuit-template.md`.

Key rules:
- Never restrict to a monolithic "written" or "oral" label — detail each track separately.
- The contract lives strictly at `<pursuit_root>/PURSUIT.md`. No split-brain MOCs.
- Never generate standalone markdown `Error Ledger.md` files; error tracking is handled dynamically via `.understory/srs.sqlite`.

### 5. Anchor in Root Atlas & MOC Link

- Identify upstream parent topics in `20_Concepts/00_Concepts Atlas.md` and record them in Section 6 of `PURSUIT.md`.
- If a parent course MOC exists, append a transclusion link:
  ```markdown
  ## Operational Pursuit Contract
  - **Specification:** [[PURSUIT]]
  - **Concept Atlas Anchor:** [[20_Concepts/00_Concepts Atlas]]
  ![[PURSUIT#2. Evaluation Physics & Scoring]]
  ```

## Completion Checklist
- [ ] Asked for files to cannibalize and proposed canonical names.
- [ ] Pre-scanned all provided material before asking questions.
- [ ] Conducted single strategic grilling round with recommendation-first defaults.
- [ ] Stamped `PURSUIT.md` with freeform modality tracks.
- [ ] Linked into parent MOC and anchored to `20_Concepts/00_Concepts Atlas.md`.
- [ ] Verified zero `Error Ledger.md` files were created.
