# Source Modality 2: Long-Form Literature (Book-to-Skill)

Operational protocol for transforming books, academic monographs, technical papers, and long-form publications into modular Topology C skills.

---

## 1. Trigger & Scope

Use when:
- Ingesting a published monograph, technical manual, or textbook (PDF, EPUB, DOCX, Markdown).
- Extracting authoritative domain methodologies, decision frameworks, and heuristic invariants.
- Target text addresses an active pursuit in `00_Life_Atlas.md` or a recurring engineering bottleneck.

---

## 2. Ingestion Modes: Grounded vs. Research Synthesis

Determine extraction mode based on source media availability:

| Mode | Grounded Flag | Input Required | Output Provenance |
|---|---|---|---|
| **Mode A: Grounded Extraction** | `grounded: true` | Raw media file exists locally (PDF/EPUB/text) | Extracted via `bin/extract-media`; citations cite verbatim pages/sections |
| **Mode B: Research Synthesis** | `grounded: false` | No local media file; authored from authoritative domain knowledge | Provenance marks `grounded: false` with complete bibliographic attribution |

---

## 3. The 5-Stage Literature Ingestion Pipeline

```
[Raw Media] ──> Stage 1: Triage & Deduplication
                     │
                     ▼
                Stage 2: Mechanical Extraction (`bin/extract-media`)
                     │
                     ▼
                Stage 3: Token Budgeting & REPL Slicing
                     │
                     ▼
                Stage 4: Topology C Synthesis (`SKILL.md` + Sibling Modules)
                     │
                     ▼
                Stage 5: Shelf Quarantine & Provenance Verification
```

### Stage 1: Triage & Deduplication
1. Check `plugins/shelf/reading-list.md` and repository skills to verify the work has not already been ingested or cannibalized.
2. Confirm the work introduces actionable decision frameworks rather than passive declarative facts. (Declarative course notes belong in Obsidian Vault `20_Concepts/`, not in agent skills).

### Stage 2: Mechanical Extraction via `bin/extract-media`
Execute the zero-token media extraction ladder:
```bash
bin/extract-media path/to/book.pdf --output-dir .scratch/ingest
```
For technical PDFs with mathematical tables and algorithms, pass `--mode technical`:
```bash
bin/extract-media path/to/paper.pdf --mode technical --output-dir .scratch/ingest
```
This produces:
- `.scratch/ingest/<stem>/staged.md`: Sanitized Markdown with semantic page anchors.
- `.scratch/ingest/<stem>/metadata.json`: Chapter boundaries, line offsets, token estimates, and attachments.

### Stage 3: Token Budgeting & REPL Slicing
Check `estimated_tokens` in `metadata.json`:
- **If $\le 50\text{k}$ tokens**: Read directly or inspect relevant chapters in full.
- **If $> 50\text{k}$ tokens**: Do NOT load the whole file into session context. Use python or sed to slice individual chapters by line offset:
  ```python
  # Read specific chapter from metadata.json line boundaries
  from pathlib import Path
  lines = Path(".scratch/ingest/<stem>/staged.md").read_text().splitlines()
  chapter_content = "\n".join(lines[start_line:end_line])
  ```

### Stage 4: Topology C Synthesis
Scaffold the skill directory under `plugins/shelf/skills/<slug>/`:
```
plugins/shelf/skills/<slug>/
├── SKILL.md          # Router & operational core (<= 150 lines)
├── cheatsheet.md     # 1-page quick reference, judgment rules, heuristics
├── patterns.md       # Concrete code or workflow implementation patterns
├── glossary.md       # Domain terms, canonical formulas, anti-synonyms
└── references/       # In-depth theoretical derivations, citations, source notes
```

#### Required Frontmatter Provenance:
```yaml
---
name: slug-name
description: "Brief summary of what this skill does and trigger conditions."
disable-model-invocation: true
provenance:
  mode: grounded-extraction  # or research-synthesis
  grounded: true             # or false
  source: path/to/source.pdf # or bibliographic citation
---
```

#### Byline Invariant:
The body of `SKILL.md` MUST include an author byline:
```markdown
**Author**: First Last (Year)
```

### Stage 5: Shelf Quarantine & Verification
1. Place newly generated skills in `plugins/shelf/skills/<slug>/`.
2. Ensure `disable-model-invocation: true` is present so it spends 0 tokens at session startup.
3. Verify integrity:
   ```bash
   bin/check-provenance
   ```
4. Update `plugins/shelf/reading-list.md` to record the newly queued or synthesized status.
5. Promotion: Only when a live session actively requires the skill, move it to an active plugin (`plugins/<plugin>/skills/<slug>/`) via `git mv` and remove `disable-model-invocation: true`.
