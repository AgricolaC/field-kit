---
name: literature-review
description: "Conduct systematic, multi-database literature reviews: scoping, searching, screening, extraction, synthesis, and citation verification. Use when conducting a systematic review, research synthesis, scoping review, or writing a literature review section for a paper or thesis. Minimum 3 databases. Records every search string and date."
disable-model-invocation: true
---

# literature-review

Systematic literature review following PRISMA methodology — seven phases from scoping to verified output.

> Grafted from K-Dense scientific-agent-skills `literature-review` v1.10. Stripped: external `parallel-cli` dependency (not shipped), `scientific-schematics` mandatory figure requirement, `brand-guidelines`/`internal-comms` BYOK integrations, K-Dense attribution footer. Preserved: 7-phase methodology, PRISMA guidance, citation style references, verification tooling. Bundled scripts in `scripts/`.

---

## Field-kit invariants (apply before every review)

**1. Retrieval contract before action.** Define the research question, inclusion/exclusion criteria, database list, and date range before searching. A review that cannot reproduce its own search is not systematic.

**2. Provenance output always.** Record every search string, database, date, result count, and screening decision. These are the audit trail — without them the review cannot be replicated.

**3. Fail visible, not plausible.** Report partial results as partial. If a database returned zero results, say so explicitly. Never summarize a two-database search as a "comprehensive review." Publication bias is a documented limitation, not a rounding error.

---

## Core workflow

Seven phases. Run in order. Do not skip citation verification.

### Phase 1: Planning and scoping
Define:
- Research question (use PICO/PECO/FINER where applicable — see [`research:hypothesis-generation`](../hypothesis-generation/SKILL.md) for question framing)
- Inclusion/exclusion criteria (population, intervention, comparator, outcome, study design, date range)
- Database list (minimum 3; see Phase 2)
- Search strategy outline (MeSH terms, Boolean operators, synonyms)

### Phase 2: Systematic literature search
Search **at minimum 3 databases**. Coverage differs sharply — single-source searches produce biased reference lists.

**Recommended for general/STEM/ML research:**
- **OpenAlex** — 250M+ works, all fields, REST API, no key required
- **Semantic Scholar** — 200M+ papers, AI TLDRs, citation graphs
- **arXiv** — physics, math, CS, ML preprints (Atom API, 1 req/3s)
- **Crossref** — DOI metadata, journal/funder info
- **Google Scholar** — broadest reach but rate-limited (use `scholarly` Python package; supplement only)

**For biomedical/life science topics:**
- **PubMed** (35M+ citations, MeSH terms)
- **Europe PMC** (PubMed + PMC + preprints in one index; full-text keyword search)

Use [`research:paper-lookup`](../paper-lookup/SKILL.md) for API calls and [`research:citation-management`](../citation-management/SKILL.md) for OpenAlex/PubMed search scripts.

Record for each database: search string used, date, raw result count, filters applied.

### Phase 3: Screening and selection
Screen in order: **title → abstract → full text**. Document counts at each stage for PRISMA flow.
- Record reasons for exclusions at full-text stage
- Deduplicate records across databases before screening (DOI/title dedup)
- Distinguish records from studies — link preprints, protocols, and follow-up reports via trial IDs

### Phase 4: Data extraction and quality assessment
For each included study, extract to a structured template:
- Authors, year, venue, DOI
- Study design, population, intervention, comparator, outcome
- Key findings and effect sizes
- Limitations and risk-of-bias assessment (use GRADE, Cochrane RoB 2, or appropriate tool)

Use `assets/review_template.md`.

### Phase 5: Synthesis and analysis
- **Organize thematically** — group by themes, not by individual studies
- **Synthesize across studies** — compare, contrast, identify patterns and contradictions
- **Assess evidence quality** — distinguish strong/weak/inconsistent evidence
- **Identify gaps** — what is understudied or missing

### Phase 6: Citation verification
Run verification from your project directory before finalizing any bibliography:

```bash
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/verify_citations.py" review.md
```

Script in `scripts/verify_citations.py`. Checks DOIs resolve via CrossRef and writes `review_citation_report.json`.

### Phase 7: Document generation
Generate output with complete bibliography (from your project directory):

```bash
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/search_databases.py" results.json --format markdown --output review.md
# For PDF: pandoc review.md -o review.pdf (requires pandoc + mactex)
```

Citation styles reference: `references/citation_styles.md` (APA, Nature, Vancouver, Chicago, IEEE).

---

## Common pitfalls

1. **Single database search** — always search minimum 3
2. **No search documentation** — record every search string and date before you forget
3. **Study-by-study summary** — synthesize thematically, not sequentially
4. **Unverified citations** — always run `verify_citations.py`
5. **Ignoring preprints** — include bioRxiv, medRxiv, arXiv for current work
6. **Publication bias unlabeled** — note the limitation explicitly

---

## PRISMA checklist

For systematic reviews follow [PRISMA 2020](http://www.prisma-statement.org/):
- Flow diagram: records identified → deduplicated → screened → full text assessed → included
- Counts at each stage
- Reasons for exclusion at full-text stage

---

## Vault integration

Literature reviews feed the vault pipeline:
1. Export each included study's metadata to `10_Literature/` using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md)
2. Distill findings into permanent concept notes using [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens)
3. Formulate SRS cards from key findings using [`vault:learn`](../../../vault/skills/learn/SKILL.md) (formulate playbook)
4. Check vault health after ingestion: [`vault:vault-health`](../../../vault/skills/vault-health/SKILL.md)

---

## External resources

- PRISMA 2020: http://www.prisma-statement.org/
- Cochrane Handbook: https://training.cochrane.org/handbook
- PubMed Advanced Search: https://pubmed.ncbi.nlm.nih.gov/advanced/
- OpenAlex API docs: https://docs.openalex.org/
