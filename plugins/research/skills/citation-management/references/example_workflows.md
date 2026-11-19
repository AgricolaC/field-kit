# Example Workflows

Four end-to-end worked examples: building a bibliography for a paper, converting a
list of DOIs, cleaning an existing BibTeX file, and finding and citing seminal papers.

## Example Workflows

### Example 1: Building a Bibliography for a Paper

```bash
# Step 1: Discover papers and gather identifiers using research:paper-lookup
# (e.g. search OpenAlex, PubMed, arXiv and collect identifiers into identifiers.txt)

# Step 2: Extract metadata from identifiers
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/extract_metadata.py" \
  --input identifiers.txt \
  --output combined.bib

# Step 3: Add specific papers you already know
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/doi_to_bibtex.py" 10.1038/s41586-021-03819-2 >> combined.bib
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/doi_to_bibtex.py" 10.1126/science.aam9317 >> combined.bib

# Step 4: Format and deduplicate
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/format_bibtex.py" combined.bib \
  --deduplicate \
  --sort year \
  --descending \
  --output formatted.bib

# Step 6: Validate
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/validate_citations.py" formatted.bib \
  --report validation.json

# Step 7: Review any issues
cat validation.json | grep -A 3 '"errors"'

# Step 8: Use in LaTeX
# \bibliography{final_references}
```

### Example 2: Converting a List of DOIs

```bash
# You have a text file with DOIs (one per line)
# dois.txt contains:
# 10.1038/s41586-021-03819-2
# 10.1126/science.aam9317
# 10.1016/j.cell.2023.01.001

# Convert all to BibTeX
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/doi_to_bibtex.py" --input dois.txt --output references.bib

# Validate the result
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/validate_citations.py" references.bib --verbose
```

### Example 3: Cleaning an Existing BibTeX File

```bash
# You have a messy BibTeX file from various sources
# Clean it up systematically

# Step 1: Format and standardize
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/format_bibtex.py" messy_references.bib \
  --output step1_formatted.bib

# Step 2: Remove duplicates
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/format_bibtex.py" step1_formatted.bib \
  --deduplicate \
  --output step2_deduplicated.bib

# Step 3: Check what is still wrong before sorting
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/validate_citations.py" step2_deduplicated.bib \
  --report step3_validation.json

# Step 4: Sort by year
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/format_bibtex.py" step2_deduplicated.bib \
  --sort year \
  --descending \
  --output clean_references.bib

# Step 5: Final validation report
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/validate_citations.py" clean_references.bib \
  --report final_validation.json \
  --verbose

# Review report
cat final_validation.json
```

### Example 4: Citing Seminal Papers from Discovery Queries

```bash
# 1. Discover seminal papers using research:paper-lookup
# (e.g. query OpenAlex sorted by citations to find influential works)

# 2. Extract metadata and convert identifiers to BibTeX
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/extract_metadata.py" \
  --input seminal_identifiers.txt \
  --output alphafold_refs.bib

# 3. Format, rekey, and validate
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/format_bibtex.py" alphafold_refs.bib --deduplicate --output clean.bib
python "${CLAUDE_PLUGIN_ROOT}/skills/citation-management/scripts/validate_citations.py" clean.bib
```
