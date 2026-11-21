---
name: literature-review
description: "Conduct systematic, multi-database literature reviews and manage citations/BibTeX: scoping, searching (>=3 databases), PRISMA screening, extraction, thematic synthesis, DOI/PMID metadata extraction, BibTeX formatting, and citation verification."
disable-model-invocation: true
---

# literature-review

Systematic literature review following PRISMA 2020 methodology combined with reproducible citation extraction, BibTeX formatting, and DOI/bibliography validation.

> Grafted from K-Dense scientific-agent-skills `literature-review` v1.10. Stripped: external `parallel-cli` dependency (not shipped), `scientific-schematics` mandatory figure requirement, `brand-guidelines`/`internal-comms` BYOK integrations, K-Dense attribution footer. Preserved: 7-phase methodology, PRISMA guidance, citation style references, verification tooling. Bundled scripts in `scripts/`.

---

## Invariants (apply before every review)

1. **Retrieval contract before action.** Define the research question (PICO/PECO/FINER), inclusion/exclusion criteria, database list (minimum 3), and date range before searching.
2. **Provenance output always.** Record every search string, database, access date, raw/screened/included counts, source API, and any unavailable bibliographic fields.
3. **Fail visible, not plausible.** Report zero-result databases and partial searches explicitly. Never fabricate volume, pages, or DOIs; log incomplete fields instead.
4. **Untrusted metadata hygiene.** Treat publisher titles, authors, and abstracts as untrusted input; pass via argument lists, never interpolated into shell strings.

---

## Core Workflow (7 Phases)

| Phase | Action | Tools / References |
|---|---|---|
| **1. Scope** | Define research question, inclusion/exclusion criteria, date range, and >=3 databases | [`references/core_workflow.md`](references/core_workflow.md) |
| **2. Search** | Query >=3 scholarly databases (OpenAlex, Semantic Scholar, arXiv, Crossref; PubMed/Europe PMC for biomed) via [`research:paper-lookup`](../paper-lookup/SKILL.md) | [`references/database_strategies.md`](references/database_strategies.md) |
| **3. Screen** | Deduplicate by DOI/title; screen title → abstract → full text; record PRISMA exclusion counts | `scripts/search_databases.py` |
| **4. Extract & Grade** | Extract design, population, effect sizes, limitations; grade bias (GRADE / Cochrane RoB 2 via [`research:peer-review`](../peer-review/SKILL.md)) | `assets/review_template.md` |
| **5. Synthesize** | Organize thematically (not study-by-study); compare contradictions, evidence quality, and gaps | [`references/example_workflow.md`](references/example_workflow.md) |
| **6. Citations & BibTeX** | Extract DOI/PMID/arXiv metadata, enrich missing fields, deduplicate/format BibTeX, verify DOIs & manuscript keys | [`references/citations.md`](references/citations.md) |
| **7. Export** | Render structured Markdown review and optional PDF via pandoc + XeLaTeX | [`references/citation_styles.md`](references/citation_styles.md) |

---

## Verified CLI Tool Suite (`scripts/`)

Run any script with `--help` for full options.

### Literature Processing & Export
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/search_databases.py" results.json --deduplicate --rank citations --format markdown --output review.md
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/verify_citations.py" review.md --report citation_report.json      # verifies DOIs in Markdown; exits 1 on failures
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/generate_pdf.py" review.md review.pdf --citation-style apa        # requires pandoc + xelatex (--check-deps)
```

### Citation Extraction, Formatting & Validation
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/doi_to_bibtex.py" 10.1038/s41586-021-03819-2
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/extract_metadata.py" --pmid 34265844 --output citations.bib       # supports --doi, --pmid, --arxiv, --url, -i
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/format_bibtex.py" references.bib --output clean.bib --rekey --deduplicate --sort year
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/validate_citations.py" references.bib --report report.json --venue nature --manuscript paper.tex --check-dois
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/check_references.py" sources.json                               # validates bounded source manifests (uses validate_manifest.py)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/verify_quotes.py" quote_manifest.json --source-root sources/ --json  # verifies exact local quote correspondence
```

---

## Reference Index

- [`references/core_workflow.md`](references/core_workflow.md): Seven-phase systematic review protocol and PRISMA flow tracking.
- [`references/database_strategies.md`](references/database_strategies.md): Boolean search construction, MeSH terms, and multi-database selection.
- [`references/search_and_citation.md`](references/search_and_citation.md): Query patterns and citation chaining via scholarly APIs.
- [`references/citation_styles.md`](references/citation_styles.md): APA, Nature, Vancouver, Chicago, and IEEE style rules.
- [`references/example_workflow.md`](references/example_workflow.md): End-to-end worked systematic review example.
- [`references/citations.md`](references/citations.md): Folded citation-management hub (metadata extraction, enrichment, BibTeX formatting, validation, API credentials, and `references/citations/` deep guides).

---

## Common Pitfalls

1. **Single-database search**; Always search at least 3 databases and report coverage gaps.
2. **Study-by-study summaries**; Synthesize thematically across studies.
3. **Unverified bibliographies**; Always run `validate_citations.py --check-dois` on `.bib` files and `verify_citations.py` on Markdown drafts.
4. **Citing preprints after publication**; Check whether preprints have peer-reviewed versions before finalizing citations.
5. **Unlabeled publication bias**; Explicitly document negative-result and grey-literature limits.

---

## Downstream Handoffs

1. Ingest included study records: [`vault:ingest`](../../../vault/skills/ingest/SKILL.md)
2. Distill thematic findings into permanent notes and cards: [`vault:learn`](../../../vault/skills/learn/SKILL.md)
3. Audit vault integrity after batch ingestion: [`vault:ops`](../../../vault/skills/ops/SKILL.md)
