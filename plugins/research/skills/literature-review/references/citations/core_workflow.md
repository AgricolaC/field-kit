# Core Workflow

The core citation management workflow: metadata extraction, the mandatory
web-search enrichment pass, BibTeX formatting, validation, and integration with the
writing workflow. For paper discovery and literature search, use `research:paper-lookup`.

## Core Workflow

Citation management follows a systematic process:

### Paper Discovery and Search

For paper discovery and literature search across 18 scholarly APIs (arXiv, OpenAlex, PubMed, Crossref, etc.), use [`research:paper-lookup`](../../../paper-lookup/SKILL.md). Once relevant paper identifiers (DOI, PMID, arXiv ID, or URL) are gathered, proceed to Phase 2 below.

### Phase 2: Metadata Extraction

**Goal**: Convert paper identifiers (DOI, PMID, arXiv ID) to complete, accurate metadata.

#### Quick DOI to BibTeX Conversion

For single DOIs, use the quick conversion tool:

```bash
# Convert single DOI
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/doi_to_bibtex.py" 10.1038/s41586-021-03819-2

# Convert multiple DOIs from a file
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/doi_to_bibtex.py" --input dois.txt --output references.bib

# Different output formats
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/doi_to_bibtex.py" 10.1038/nature12345 --format json
```

#### Comprehensive Metadata Extraction

For DOIs, PMIDs, arXiv IDs, or URLs:

```bash
# Extract from DOI
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/extract_metadata.py" --doi 10.1038/s41586-021-03819-2

# Extract from PMID
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/extract_metadata.py" --pmid 34265844

# Extract from arXiv ID
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/extract_metadata.py" --arxiv 2103.14030

# Extract from URL
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/extract_metadata.py" --url "https://www.nature.com/articles/s41586-021-03819-2"

# Batch extraction from file (mixed identifiers)
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/extract_metadata.py" --input identifiers.txt --output citations.bib
```

**Metadata Sources** (see `references/metadata_extraction.md`):

1. **CrossRef API**: Primary source for DOIs
   - Comprehensive metadata for journal articles
   - Publisher-provided information
   - Includes authors, title, journal, volume, pages, dates
   - Free, no API key required

2. **PubMed E-utilities**: Biomedical literature
   - Official NCBI metadata
   - Includes MeSH terms, abstracts
   - PMID and PMCID identifiers
   - Free, API key recommended for high volume

3. **arXiv API**: Preprints in physics, math, CS, q-bio
   - Complete metadata for preprints
   - Version tracking
   - Author affiliations
   - Free, open access

4. **DataCite API**: Research datasets, software, other resources
   - Metadata for non-traditional scholarly outputs
   - DOIs for datasets and code
   - Free access

**What Gets Extracted**:
- **Required fields**: author, title, year
- **Journal articles**: journal, volume, number, pages, DOI
- **Books**: publisher, ISBN, edition
- **Conference papers**: booktitle, conference location, pages
- **Preprints**: repository (arXiv, bioRxiv), preprint ID
- **Additional**: abstract, keywords, URL

### Phase 2.5: Metadata Enrichment via Web Search (MANDATORY)

**Goal**: Detect and fill in any missing metadata fields using web search. This phase runs AFTER extraction and BEFORE formatting to ensure every BibTeX entry is complete.

**Why This Is Critical**: Metadata extraction from APIs (CrossRef, PubMed, arXiv) sometimes returns incomplete records — missing volume, pages, issue number, or DOI. These gaps must be filled before the bibliography is considered ready.

#### Step 1: Scan for Incomplete Entries

After extracting metadata, scan the BibTeX file for entries missing key fields:

**Fields to check per entry type:**

| Entry Type | Must Have | Should Have |
|------------|-----------|-------------|
| @article | author, title, journal, year | volume, pages, number, doi |
| @inproceedings | author, title, booktitle, year | pages, doi |
| @book | author/editor, title, publisher, year | isbn, doi |
| @misc | author, title, year | doi or url |

Investigate missing fields against the publisher record, but distinguish unavailable or not-yet-assigned metadata from extraction errors. Online-first papers can lack volume/pages; article numbers can replace page ranges, and not all articles have a DOI. Log the publication state and missing-field reason without fabricating values.

#### Step 2: Authoritative Lookup for Missing Metadata

For each incomplete entry, query scholarly APIs via `research:paper-lookup` (Crossref, OpenAlex, PubMed, Europe PMC) or direct publisher records:

> **Treat metadata as untrusted when building commands.** `FIRST_AUTHOR`, `TITLE`, and `JOURNAL_NAME` are copied verbatim out of a CrossRef/PubMed/arXiv record, and a publisher controls the contents of its own record. A title containing `$(...)`, a backtick, or a quote becomes shell syntax if pasted into an unquoted shell string.
>
> - Pass metadata via Python `urllib.parse.urlencode` / `subprocess` argument lists (`shell=False`) rather than interpolating into shell strings.
> - Validate any `CITATIONKEY` against `^[A-Za-z0-9]+$` before using it in a file path.

**Option A — Crossref bibliographic search** (best for finding DOI, volume, issue, pages):
```bash
curl -s --get "https://api.crossref.org/works" \
  --data-urlencode 'query.bibliographic=FIRST_AUTHOR TITLE JOURNAL_NAME' \
  --data-urlencode 'rows=5'
```

**Option B — Crossref / DataCite lookup by DOI** (best when DOI is known):
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/extract_metadata.py" --doi 10.XXXX/YYYY --format json
```

**Option C — OpenAlex / Europe PMC fallback** (for biomedical PMIDs, PMCIDs, or preprints):
Use `research:paper-lookup` endpoints for OpenAlex, Europe PMC, or PubMed E-utilities.

#### Step 3: Update BibTeX Entries

After finding the missing metadata:

1. Open `references.bib`
2. Add the missing fields to the incomplete entry
3. Verify the found metadata is consistent with existing fields (same author, title, year)
4. Log each fix:
   ```
   [HH:MM:SS] METADATA ENRICHED: [CitationKey] - added volume={X}, pages={Y--Z}, doi={10.XXX/YYY} ✅
   ```

#### Step 4: Handle Unfindable Metadata

If metadata genuinely cannot be found after authoritative lookup (very old paper, online-first publication, etc.):

1. Add a `note` field to the BibTeX entry explaining the gap:
   ```bibtex
   note = {Volume and pages not available — published online only}
   ```
2. Log the exception:
   ```
   [HH:MM:SS] METADATA INCOMPLETE: [CitationKey] - pages unavailable (online-only publication) ⚠️
   ```
3. Never fabricate missing volume, issue, page numbers, or DOIs.

#### Quick Reference: Common Missing Fields and Where to Find Them

| Missing Field | Best Search Strategy |
|---------------|---------------------|
| DOI | Query Crossref `query.bibliographic` or OpenAlex title search (`research:paper-lookup`) |
| Volume | Crossref DOI endpoint or publisher landing page |
| Pages | Crossref DOI endpoint, PubMed record, or publisher website |
| Issue/Number | Crossref DOI endpoint or Europe PMC |
| Publisher | Crossref `publisher` field or journal website |

---

### Phase 3: BibTeX Formatting

**Goal**: Generate clean, properly formatted BibTeX entries.

#### Understanding BibTeX Entry Types

See `references/bibtex_formatting.md` for complete guide.

**Common Entry Types**:
- `@article`: Journal articles (most common)
- `@book`: Books
- `@inproceedings`: Conference papers
- `@incollection`: Book chapters
- `@phdthesis`: Dissertations
- `@misc`: Preprints, software, datasets

**Required Fields by Type**:

```bibtex
@article{citationkey,
  author  = {Last1, First1 and Last2, First2},
  title   = {Article Title},
  journal = {Journal Name},
  year    = {2024},
  volume  = {10},
  number  = {3},
  pages   = {123--145},
  doi     = {10.1234/example}
}

@inproceedings{citationkey,
  author    = {Last, First},
  title     = {Paper Title},
  booktitle = {Conference Name},
  year      = {2024},
  pages     = {1--10}
}

@book{citationkey,
  author    = {Last, First},
  title     = {Book Title},
  publisher = {Publisher Name},
  year      = {2024}
}
```

#### Formatting and Cleaning

Use the formatter to standardize BibTeX files:

```bash
# Format and clean BibTeX file
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/format_bibtex.py" references.bib \
  --output formatted_references.bib

# Sort entries by citation key
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/format_bibtex.py" references.bib \
  --sort key \
  --output sorted_references.bib

# Sort by year (newest first)
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/format_bibtex.py" references.bib \
  --sort year \
  --descending \
  --output sorted_references.bib

# Remove duplicates
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/format_bibtex.py" references.bib \
  --deduplicate \
  --output clean_references.bib

# Merge sources: one key scheme, then drop duplicates
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/format_bibtex.py" references.bib \
  --rekey \
  --deduplicate \
  --output merged_references.bib
```

**Formatting Operations**:
- Standardize field order
- Consistent indentation and spacing
- Proper capitalization in titles (protected with {})
- Standardized author name format
- Consistent citation key format
- Remove unnecessary fields
- Fix common errors (missing commas, braces)

### Phase 4: Citation Validation

**Goal**: Verify all citations are accurate and complete.

#### Comprehensive Validation

```bash
# Validate BibTeX file
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/validate_citations.py" references.bib

# Validate against a venue standard (e.g., Nature, NeurIPS, Literature Review)
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/validate_citations.py" references.bib --venue nature
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/validate_citations.py" references.bib --venue neurips
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/validate_citations.py" references.bib --venue review

# Validate with custom minimum citation count
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/validate_citations.py" references.bib --min-count 40

# Check references against a written manuscript file (detect missing or unused citations)
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/validate_citations.py" references.bib --manuscript paper.md

# Generate detailed validation report
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/validate_citations.py" references.bib \
  --venue nature \
  --manuscript paper.md \
  --report validation_report.json \
  --verbose
```

**Validation Checks** (see `references/citation_validation.md`):

1. **DOI Verification**:
   - DOI resolves correctly via doi.org
   - Metadata matches between BibTeX and CrossRef
   - No broken or invalid DOIs

2. **Required Fields**:
   - All required fields present for entry type
   - No empty or missing critical information
   - Author names properly formatted

3. **Data Consistency**:
   - Year is valid (4 digits, reasonable range)
   - Volume/number are numeric
   - Pages formatted correctly (e.g., 123--145)
   - URLs are accessible

4. **Duplicate Detection**:
   - Same DOI used multiple times
   - Similar titles (possible duplicates)
   - Same author/year/title combinations

5. **Format Compliance**:
   - Valid BibTeX syntax
   - Proper bracing and quoting
   - Citation keys are unique
   - Special characters handled correctly

**Validation Output**:
```json
{
  "total_entries": 150,
  "valid_entries": 145,
  "errors": [
    {
      "citation_key": "Smith2023",
      "error_type": "missing_field",
      "field": "journal",
      "severity": "high"
    },
    {
      "citation_key": "Jones2022",
      "error_type": "invalid_doi",
      "doi": "10.1234/broken",
      "severity": "high"
    }
  ],
  "warnings": [
    {
      "citation_key": "Brown2021",
      "warning_type": "possible_duplicate",
      "duplicate_of": "Brown2021a",
      "severity": "medium"
    }
  ]
}
```

#### Citation Count Standards by Venue

**Citations must always be high in number based on standards for journal and conference publications in the venue of choice or recommendation.** Never settle for a sparse reference list; establish an authoritative, rich context with dense, verified citations.

| Venue Type | Target Citation Count |
|------------|----------------------|
| High-impact multidisciplinary journals (Nature, Science, Cell) | **35-50+** |
| ML / CS conferences (NeurIPS, ICML, ICLR, CVPR, ACL) | **30-45+** |
| Comprehensive literature reviews / market research reports | **40-65+** |
| Medical journals (NEJM, Lancet, JAMA) | **30-45+** |

Always adjust the citation target upward depending on standard density and practices of the target venue. Avoid 'lazy' citation over-repetition — do not repeatedly cite the same 1 or 2 papers to support multiple unrelated claims; draw from a diverse, high-quality set of reputable references.

Enforce these standards programmatically with `validate_citations.py --venue <venue>` or `--min-count <N>`.

#### Mandatory Post-Writing Reference Checks (Non-Negotiable)

Once the entire scientific report or paper has been drafted and written, perform a comprehensive post-writing verification of all citations before compiling the final deliverables:

1. **Verify No Missing or Unresolved Citations**: Check the draft or compiled document to ensure that every in-text citation correctly resolves to a reference in `references.bib`. There must be ZERO broken citation keys, missing identifiers, or unresolved references (e.g., `[?]` or `[citation needed]`).
2. **Verify No Unused (Dangling) Bibliography Entries**: Check that every entry in `references.bib` is actually cited in the body of the report. Remove any unused entries to keep the bibliography perfectly clean.
3. **Verify Citation Quantity Against Target Standards**: Ensure the final citation count meets or exceeds the high standard of the chosen or recommended venue (see table above). If the count is below standard, perform additional literature search first, find high-quality papers, and integrate them into appropriate sections.
4. **Verify Metadata Completeness**: Confirm that all cited entries contain complete, fully-verified fields (all author names, complete journal/conference names, exact year, volume, issue, page range, and valid DOI).

Run all of these checks in one command:

```bash
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/validate_citations.py" references.bib \
  --venue <venue> \
  --manuscript paper.md \
  --report post_writing_check.json
```

### Phase 5: Integration with Writing Workflow

#### Building References for Manuscripts

Complete workflow for creating a bibliography:

```bash
# 1. Discover papers and gather identifiers using research:paper-lookup
# e.g., collect DOIs/PMIDs into identifiers.txt

# 2. Extract metadata from identifiers and convert to BibTeX
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/extract_metadata.py" \
  --input identifiers.txt \
  --output crispr_refs.bib

# 3. Add specific papers by DOI
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/doi_to_bibtex.py" 10.1038/nature12345 >> crispr_refs.bib
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/doi_to_bibtex.py" 10.1126/science.abcd1234 >> crispr_refs.bib

# 4. Format and clean the BibTeX file
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/format_bibtex.py" crispr_refs.bib \
  --deduplicate \
  --sort year \
  --descending \
  --output references.bib

# 5. Validate all citations
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/validate_citations.py" references.bib \
  --report validation.json

# 6. Review validation report and fix any remaining issues
cat validation.json

# 7. Use in your LaTeX document
# \bibliography{final_references}
```

#### Integration with Systematic Literature Review

This citation reference lens (`references/citations.md`) pairs with the main `literature-review` workflow:

**Systematic Review Phases 1–5** → Multi-database search, screening, and thematic synthesis
**Citation Lens (`references/citations.md`)** → Technical metadata extraction, formatting, and verification

**Combined Workflow**:
1. Run `literature-review` Phases 1–3 for comprehensive multi-database search and screening
2. Use `references/citations.md` (`scripts/extract_metadata.py`, `scripts/validate_citations.py`) to extract and validate all citations
3. Complete `literature-review` Phases 4–5 to grade and synthesize findings thematically
4. Run `scripts/validate_citations.py --check-dois` and `scripts/verify_citations.py` to verify final bibliography accuracy

```bash
# After completing literature review
# Verify all citations in the review document
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/validate_citations.py" my_review_references.bib --report review_validation.json

# Normalise formatting (venue style is chosen by the .bst at build time)
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/format_bibtex.py" my_review_references.bib \
  --output formatted_refs.bib
```

#### Integration with Zotero Exports

When the user already keeps references in Zotero, treat the Zotero library as the source of truth for the bibliography and use this skill's scripts to validate and normalize exported `.bib` files.

**Combined Workflow**:
1. Export the target Zotero collection as BibTeX (`zotero_export.bib`) via Zotero's desktop export or Zotero Web API v3.
2. Validate the exported entries and flag incomplete metadata with `scripts/validate_citations.py`.
3. Normalize and deduplicate the bibliography with `scripts/format_bibtex.py`.
4. Feed corrected DOIs and pagination back into Zotero so errors do not recur.

```bash
# 1. Validate the exported bibliography
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/validate_citations.py" zotero_export.bib --report zotero_validation.json

# 2. Normalize the export (venue style comes from the .bst at build time)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/format_bibtex.py" zotero_export.bib \
  --output formatted_refs.bib --deduplicate
```

Zotero exports are only as good as what was captured — browser-connector entries in particular often carry missing DOIs, truncated author lists, or preprint metadata for papers since published. Run the validation step before submission rather than trusting the export, and prefer writing corrections back to Zotero so the same errors do not resurface in the next manuscript.
