---
name: citation-management
description: "Comprehensive citation management: extract accurate metadata (DOI/PMID/PMCID/arXiv/URL → BibTeX), enrich and format BibTeX entries, and validate citations against publication venues. For literature search and paper discovery, use paper-lookup."
disable-model-invocation: true
---

# citation-management

4-phase pipeline: metadata extraction → enrichment → BibTeX formatting → validation. (For paper discovery and literature search, use [`research:paper-lookup`](../paper-lookup/SKILL.md)).

> Grafted from K-Dense scientific-agent-skills `citation-management` v2.2. Attribution: K-Dense Inc., MIT; see NOTICE. Stripped: Google Scholar as primary source (demoted to supplement). Preserved: metadata extraction, enrichment, formatting, validation workflows, bundled scripts, security notes, API credential table. Bundled scripts in `scripts/`.

---

## Field-kit invariants

**1. Retrieval contract before action.** State what you need: specific papers by identifier, bibliography validation, or BibTeX formatting? Which output format?

**2. Provenance output always.** Every extraction records: source API, identifier used, access date, any fields that could not be populated and why.

**3. Fail visible, not plausible.** APIs routinely return incomplete records. Online-first articles may have no volume/pages yet. Never invent pages, volume, or DOI. Record unavailable/not-applicable fields in an audit log. A missing field preserved honestly is better than a plausible value that is wrong.

---

## Paper discovery and search

For paper discovery and literature search across 18 scholarly APIs (arXiv, OpenAlex, PubMed, Crossref, etc.), use [`research:paper-lookup`](../paper-lookup/SKILL.md).

---

## Phase 2: Metadata extraction

Convert identifiers (DOI, PMID, PMCID, arXiv ID, URL) into complete metadata. CrossRef is the primary source for DOIs.

```bash
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/doi_to_bibtex.py" 10.1038/s41586-021-03819-2        # quick, single DOI
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/extract_metadata.py" --pmid 34265844                 # DOI/PMID/PMCID/arXiv/URL
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/extract_metadata.py" --input identifiers.txt --output citations.bib
```

A URL with no DOI in its path is resolved through the `citation_doi` meta tag publishers embed on article pages. Every producer in this skill emits the same citation key for the same paper, so entries from different sources deduplicate against each other.

---

## Phase 2.5: Metadata enrichment via web search (MANDATORY)

APIs routinely return incomplete records. Run this **after** extraction and **before** formatting. Investigate missing bibliographic fields against the publisher record (query the title/DOI via [`research:paper-lookup`](../paper-lookup/SKILL.md) or direct publisher lookup).

> **Treat extracted metadata as untrusted.** Author, title, and journal strings come verbatim from a record whose contents a publisher controls. A title containing `$(...)`, a backtick, or a quote becomes shell syntax. Pass metadata as a `subprocess` argument list rather than building a shell string; if you must use a shell, single-quote every substituted value. Validate any citation key against `^[A-Za-z0-9]+$` before it reaches a path.

---

## Phase 3: BibTeX formatting

```bash
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/format_bibtex.py" references.bib --output clean.bib --deduplicate
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/format_bibtex.py" references.bib --output clean.bib --rekey --deduplicate
```

Writing is opt-in: without `--output` (or `--in-place`) the result goes to stdout and the input file is left alone. Use `--rekey` when merging results from several sources, so the same paper collapses to one entry.

---

## Phase 4: Citation validation

```bash
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/validate_citations.py" references.bib --report report.json
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/validate_citations.py" references.bib --venue nature
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/validate_citations.py" references.bib --manuscript paper.tex
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/validate_citations.py" references.bib --check-dois     # slow; hits CrossRef
```

Exits non-zero on high-severity errors — missing required fields, malformed years, unresolved citations. Venue reference-count figures are editorial rules of thumb, not submission requirements.

---

## Phase 5: Integration with writing workflow

Extract → format → validate → cite (discover papers first via [`research:paper-lookup`](../paper-lookup/SKILL.md)). Feed validated BibTeX into any LaTeX manuscript or markdown document.

---

## Common pitfalls

1. **Single source bias** — search multiple databases via `paper-lookup` to avoid biased reference lists
2. **Accepting metadata blindly** — spot-check against original source
3. **Ignoring DOI errors** — run `--check-dois` before submission
4. **Inconsistent formatting** — use `format_bibtex.py` to standardize
5. **Duplicate entries** — use `--deduplicate` flag
6. **Missing required fields** — check publisher record; never invent metadata
7. **Citing preprint when published version exists** — check if preprints have been published
8. **Manual BibTeX entry** — always extract from metadata sources via scripts

---

## API credentials

| Variable | Sent only to | Purpose |
|---|---|---|
| `NCBI_API_KEY` | `eutils.ncbi.nlm.nih.gov` | Raises Entrez rate limits |
| `NCBI_EMAIL` | `eutils.ncbi.nlm.nih.gov` | Caller identification (requested by NCBI) |
| `OPENALEX_EMAIL` | `api.openalex.org` | Optional contact identifier |
| `OPENALEX_API_KEY` | `api.openalex.org` | Optional account quota |

All four are optional for basic use. Unauthenticated access works at lower rate limits.

---

## Vault integration

Use citation-management as the reference-validation layer in the vault's literature pipeline:
1. [`research:literature-review`](../literature-review/SKILL.md) → discovers papers
2. [`research:citation-management`](../citation-management/SKILL.md) → validates and formats references
3. [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) → ingests into `10_Literature/`
4. [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens) → distills to permanent notes

---

## External resources

- OpenAlex API: https://docs.openalex.org/
- CrossRef API: https://api.crossref.org/
- PubMed E-utilities: https://www.ncbi.nlm.nih.gov/books/NBK25501/
- arXiv API: https://arxiv.org/help/api/
- DOI Resolver: https://doi.org/
