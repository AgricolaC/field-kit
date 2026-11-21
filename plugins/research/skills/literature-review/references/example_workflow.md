# Example Workflow

A complete worked review from scoping through generated document.

## Example Workflow

Complete workflow for a biomedical literature review:

```bash
# 1. Create review document from template
cp assets/review_template.md crispr_sickle_cell_review.md

# 2. Query >=3 scholarly databases via research:paper-lookup
# - OpenAlex, Europe PMC (covers PubMed + bioRxiv/medRxiv), Semantic Scholar, arXiv
# - Save normalized records to combined_results.json

# 3. Aggregate and process results
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/search_databases.py" combined_results.json \
  --deduplicate \
  --rank citations \
  --year-start 2015 \
  --year-end 2024 \
  --format markdown \
  --output search_results.md \
  --summary

# 4. Screen results and extract data
# - Fetch open-access full text via Europe PMC / PMC JATS XML (paper-lookup)
# - Screen titles, abstracts, full texts and log PRISMA counts
# - Extract key data into the review document and organize by themes

# 5. Extract, format, and validate BibTeX citations
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/extract_metadata.py" --input identifiers.txt --output raw.bib
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/format_bibtex.py" raw.bib --output references.bib --rekey --deduplicate --sort year
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/validate_citations.py" references.bib --report bib_report.json --check-dois

# 6. Verify DOIs cited in the Markdown review
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/verify_citations.py" crispr_sickle_cell_review.md --report citation_report.json

# 7. Generate PDF (requires pandoc + xelatex)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/generate_pdf.py" crispr_sickle_cell_review.md crispr_sickle_cell_review.pdf \
  --citation-style nature

# 8. Review final PDF and markdown outputs
```
