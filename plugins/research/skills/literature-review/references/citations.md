# Citation Management & BibTeX Verification

4-phase citation pipeline (folded from `citation-management`): metadata extraction → enrichment → BibTeX formatting → validation. For scholarly API paper discovery, use [`research:paper-lookup`](../../paper-lookup/SKILL.md).

## Invariants

1. **Retrieval contract before action.** State target identifiers, output format, and validation scope before querying APIs.
2. **Provenance output always.** Record source API, identifier used, access date, and any fields that could not be populated.
3. **Fail visible, not plausible.** APIs routinely return incomplete records (e.g., online-first articles without volume/pages). Never invent pages, volume, or DOI; log missing fields explicitly.
4. **Treat extracted metadata as untrusted.** Author, title, and journal strings come verbatim from publisher records. Pass metadata via `subprocess` argument lists (never interpolated into shell strings) and validate citation keys against `^[A-Za-z0-9]+$` before using them in file paths.

## Workflow & Verified CLI Commands

### 1. Metadata Extraction (DOI / PMID / PMCID / arXiv / URL → BibTeX)
CrossRef is the primary source for DOIs; URLs without a DOI in the path resolve via embedded `citation_doi` meta tags. All scripts emit the same citation key for a given paper so entries deduplicate cleanly across sources.

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/doi_to_bibtex.py" 10.1038/s41586-021-03819-2
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/extract_metadata.py" --pmid 34265844
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/extract_metadata.py" --input identifiers.txt --output citations.bib
```

### 2. Metadata Enrichment
After extraction and before formatting, audit incomplete entries against publisher records via [`research:paper-lookup`](../../paper-lookup/SKILL.md) (Crossref, PubMed, Europe PMC, OpenAlex) or direct publisher lookup. Never fabricate missing fields.

### 3. BibTeX Formatting & Deduplication
Writing is opt-in: without `--output` or `--in-place`, formatted entries print to stdout. Use `--rekey` when merging records from multiple sources.

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/format_bibtex.py" references.bib --output clean.bib --deduplicate
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/format_bibtex.py" references.bib --output clean.bib --rekey --deduplicate --sort year
```

### 4. BibTeX & Manuscript Validation
Exits non-zero on high-severity errors (missing required fields, malformed years, unresolved citations).

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/validate_citations.py" references.bib --report report.json
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/validate_citations.py" references.bib --venue nature
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/validate_citations.py" references.bib --manuscript paper.tex
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/validate_citations.py" references.bib --check-dois
```

## API Credentials (Optional)

| Variable | Sent only to | Purpose |
|---|---|---|
| `NCBI_API_KEY` | `eutils.ncbi.nlm.nih.gov` | Raises Entrez rate limits |
| `NCBI_EMAIL` | `eutils.ncbi.nlm.nih.gov` | Caller identification (requested by NCBI) |
| `OPENALEX_EMAIL` | `api.openalex.org` | Optional contact identifier |
| `OPENALEX_API_KEY` | `api.openalex.org` | Optional account quota |

## Sub-References & Assets

- [`citations/core_workflow.md`](citations/core_workflow.md): End-to-end extraction, enrichment, and formatting guide.
- [`citations/metadata_extraction.md`](citations/metadata_extraction.md): Identifier resolution across CrossRef, PubMed, arXiv, and DataCite.
- [`citations/bibtex_formatting.md`](citations/bibtex_formatting.md): BibTeX entry types, field rules, and key conventions.
- [`citations/citation_validation.md`](citations/citation_validation.md): Validation rules, DOI checks, and manuscript cross-referencing.
- [`citations/best_practices.md`](citations/best_practices.md): Preprint-to-published upgrades and hygiene rules.
- [`citations/example_workflows.md`](citations/example_workflows.md): Worked examples.
- [`citations/script_reference.md`](citations/script_reference.md): Detailed script options.
- Assets: `../assets/bibtex_template.bib`, `../assets/citation_checklist.md`.
