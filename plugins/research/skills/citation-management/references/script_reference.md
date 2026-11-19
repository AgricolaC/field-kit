# Bundled Script Reference

Purpose, arguments, and usage examples for each script in `scripts/`:
`extract_metadata.py`, `validate_citations.py`, `format_bibtex.py`, and
`doi_to_bibtex.py`.

For literature search and paper discovery across OpenAlex, PubMed, and 16 other APIs, use `research:paper-lookup`.

`_common.py` is not a command. It holds the brace-aware BibTeX parser, the
entry renderer, the page-range normaliser, and the citation-key scheme that
every script above shares — which is what lets entries found through different
databases deduplicate against each other.

## Tools and Scripts

### extract_metadata.py

Extract complete metadata from paper identifiers.

**Features**:
- Supports DOI, PMID, arXiv ID, URL
- Queries CrossRef, PubMed, arXiv APIs
- Handles multiple identifier types
- Batch processing
- Multiple output formats

**Usage**:
```bash
# Single DOI
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/extract_metadata.py" --doi 10.1038/s41586-021-03819-2

# Single PMID
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/extract_metadata.py" --pmid 34265844

# Single arXiv ID
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/extract_metadata.py" --arxiv 2103.14030

# From URL
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/extract_metadata.py" \
  --url "https://www.nature.com/articles/s41586-021-03819-2"

# Batch processing (file with one identifier per line)
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/extract_metadata.py" \
  --input paper_ids.txt \
  --output references.bib

# Different output formats
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/extract_metadata.py" \
  --doi 10.1038/nature12345 \
  --format json  # or bibtex, yaml
```

### validate_citations.py

Validate BibTeX entries for accuracy, completeness, citation count standard compliance, and manuscript integration.

**Features**:
- DOI verification via doi.org and CrossRef
- Required field checking
- Duplicate detection
- Format validation
- **Publication standard citation count checks** against specified venues (Nature, NeurIPS, review, etc.) or custom thresholds.
- **Mandatory post-writing checks** matching manuscript citations (Markdown or LaTeX) with defined BibTeX entries to detect unresolved/missing or unused references.
- Detailed reporting

**Usage**:
```bash
# Basic validation
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/validate_citations.py" references.bib

# Validate against a venue standard (e.g., Nature, NeurIPS, Literature Review)
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/validate_citations.py" references.bib --venue nature
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/validate_citations.py" references.bib --venue neurips
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/validate_citations.py" references.bib --venue review

# Validate with custom minimum citation count
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/validate_citations.py" references.bib --min-count 40

# Check references against a written manuscript file (detect missing or unused citations)
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/validate_citations.py" references.bib --manuscript paper.md

# Combined full validation
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/validate_citations.py" references.bib \
  --venue nature \
  --manuscript paper.md \
  --report validation_report.json \
  --verbose
```

### format_bibtex.py

Format and clean BibTeX files.

**Features**:
- Standardize formatting
- Sort entries (by key, year, author)
- Remove duplicates
- Validate syntax
- Fix common errors
- Enforce citation key conventions

**Usage**:
```bash
# Basic formatting
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/format_bibtex.py" references.bib

# Sort by year (newest first)
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/format_bibtex.py" references.bib \
  --sort year \
  --descending \
  --output sorted_refs.bib

# Remove duplicates
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/format_bibtex.py" references.bib \
  --deduplicate \
  --output clean_refs.bib

# Complete cleanup
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/format_bibtex.py" references.bib \
  --rekey \
  --deduplicate \
  --sort year \
  --output final_refs.bib
```

### doi_to_bibtex.py

Quick DOI to BibTeX conversion.

**Features**:
- Fast single DOI conversion
- Batch processing
- Multiple output formats
- Clipboard support

**Usage**:
```bash
# Single DOI
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/doi_to_bibtex.py" 10.1038/s41586-021-03819-2

# Multiple DOIs
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/doi_to_bibtex.py" \
  10.1038/nature12345 \
  10.1126/science.abc1234 \
  10.1016/j.cell.2023.01.001

# From file (one DOI per line)
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/doi_to_bibtex.py" --input dois.txt --output references.bib

# Copy to clipboard (macOS; use xclip on Linux)
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/doi_to_bibtex.py" 10.1038/nature12345 | pbcopy
```
