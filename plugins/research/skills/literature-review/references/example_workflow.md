# Example Workflow

A complete worked review from scoping through generated document.

## Example Workflow

Complete workflow for a biomedical literature review:

```bash
# 1. Create review document from template
cp assets/review_template.md crispr_sickle_cell_review.md

# 2. Broad scholarly search via OpenAlex and Crossref (see research:paper-lookup)
curl -sG "https://api.openalex.org/works" \
  --data-urlencode "search=CRISPR Cas9 sickle cell disease gene therapy efficacy" \
  --data-urlencode "per-page=25" \
  -o sources/litreview_crispr_scd-openalex.json

curl -sG "https://api.crossref.org/works" \
  --data-urlencode "query=CRISPR sickle cell disease clinical trials treatment" \
  --data-urlencode "rows=25" \
  -o sources/litreview_crispr_scd-crossref.json

# 3. Search biomedical and preprint databases
# - PubMed via NCBI E-utilities (research:paper-lookup)
# - Direct API access for arXiv, Semantic Scholar, bioRxiv
# - Export normalized records into combined_results.json (schema: see core_workflow.md, step 3;
#   doi "" when null, year as a string, source and citations on every record)

# 4. Aggregate and process results (from your project directory)
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/search_databases.py" combined_results.json \
  --deduplicate \
  --rank citations \
  --year-start 2015 \
  --year-end 2024 \
  --format markdown \
  --output search_results.md \
  --summary

# 5. Screen results and extract data
# - Fetch full text from promising open-access URLs / PMCIDs using host web fetch
# - Manually screen titles, abstracts, full texts
# - Extract key data into the review document
# - Organize by themes

# 6. Write the review following template structure
# - Introduction with clear objectives
# - Detailed methodology section
# - Results organized thematically
# - Critical discussion
# - Clear conclusions

# 7. Verify all citations
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/verify_citations.py" crispr_sickle_cell_review.md

# Review the citation report
cat crispr_sickle_cell_review_citation_report.json

# Fix any failed citations and re-verify
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/verify_citations.py" crispr_sickle_cell_review.md

# 8. Generate professional PDF (from your project directory)
python "${CLAUDE_PLUGIN_ROOT}/skills/literature-review/scripts/generate_pdf.py" crispr_sickle_cell_review.md crispr_sickle_cell_review.pdf \
  --citation-style nature

# 9. Review final PDF and markdown outputs
```
