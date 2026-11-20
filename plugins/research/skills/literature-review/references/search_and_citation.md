# Database Search Guidance and Citation Styles

Per-database search guidance (coverage, syntax, and export paths) followed by the
citation style guide. See also `database_strategies.md` and `citation_styles.md`.

## Database-Specific Search Guidance

### PubMed / PubMed Central

Access via `research:paper-lookup` (NCBI E-utilities `esearch` / `efetch` or Europe PMC REST API):
```bash
# Search PubMed via E-utilities
curl -s --get "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi" \
  --data-urlencode 'db=pubmed' \
  --data-urlencode 'term="CRISPR"[Title/Abstract] AND "gene editing"[Title/Abstract]' \
  --data-urlencode 'retmax=100' --data-urlencode 'retmode=json'
```

**Search tips**:
- Use MeSH terms: `"sickle cell disease"[MeSH]`
- Field tags: `[Title]`, `[Title/Abstract]`, `[Author]`
- Date filters: `2020:2024[Publication Date]`
- Boolean operators: AND, OR, NOT
- See MeSH browser: https://meshb.nlm.nih.gov/search

### bioRxiv / medRxiv

Access via Europe PMC (`SRC:"PPR"`) for keyword search or bioRxiv/medRxiv REST API for date ranges (`research:paper-lookup`):
```bash
curl -s --get "https://www.ebi.ac.uk/europepmc/webservices/rest/search" \
  --data-urlencode 'query=(SRC:"PPR" AND "CRISPR" AND "sickle cell")' \
  --data-urlencode 'format=json&pageSize=50&resultType=lite'
```

**Important considerations**:
- Preprints are not peer-reviewed
- Verify findings with caution
- Check if preprint has been published (CrossRef)
- Note preprint version and date

### arXiv

Access via direct API or WebFetch:
```python
# Example search categories:
# q-bio.QM (Quantitative Methods)
# q-bio.GN (Genomics)
# q-bio.MN (Molecular Networks)
# cs.LG (Machine Learning)
# stat.ML (Machine Learning Statistics)

# Search format: category AND terms
search_query = "cat:q-bio.QM AND ti:\"single cell sequencing\""
```

### Semantic Scholar

Access via direct API (requires API key, or use free tier):
- 200M+ papers across all fields
- Excellent for cross-disciplinary searches
- Provides citation graphs and paper recommendations
- Use for finding highly influential papers

### Specialized Biomedical Databases

Query official REST endpoints directly and log URLs/access dates:
- **ChEMBL**: ChEMBL REST API (`https://www.ebi.ac.uk/chembl/api/data/`)
- **UniProt**: UniProt REST API (`https://rest.uniprot.org/`)
- **KEGG**: KEGG REST API (`https://rest.kegg.jp/`)
- **COSMIC**: COSMIC downloads / portal for cancer mutations
- **AlphaFold DB**: AlphaFold API (`https://alphafold.ebi.ac.uk/api/`)
- **PDB**: RCSB PDB Search & Data APIs (`https://data.rcsb.org/`)

### Citation Chaining

Expand search via citation networks using `research:paper-lookup`:

1. **Forward citations** (papers citing key papers):
   - Query Semantic Scholar `/paper/{id}/citations`, OpenAlex `cites:<work_id>`, or OpenCitations API
   - Optionally supplement with Google Scholar "Cited by"
   - Identifies newer research building on seminal work

2. **Backward citations** (references from key papers):
   - Query Semantic Scholar `/paper/{id}/references`, Crossref `reference` field, or OpenAlex `referenced_works`
   - Extract reference lists from included full-text papers (e.g., Europe PMC / PMC JATS XML)
   - Identify highly cited foundational work and papers cited by multiple included studies

## Citation Style Guide

Detailed formatting guidelines are in `references/citation_styles.md`. Quick reference:

### APA (7th Edition)
- In-text: (Smith et al., 2023)
- Reference: Smith, J. D., Johnson, M. L., & Williams, K. R. (2023). Title. *Journal*, *22*(4), 301-318. https://doi.org/10.xxx/yyy

### Nature
- In-text: Superscript numbers^1,2^
- Reference: Smith, J. D., Johnson, M. L. & Williams, K. R. Title. *Nat. Rev. Drug Discov.* **22**, 301-318 (2023).

### Vancouver
- In-text: Superscript numbers^1,2^
- Reference: Smith JD, Johnson ML, Williams KR. Title. Nat Rev Drug Discov. 2023;22(4):301-18.

**Always verify citations** with verify_citations.py before finalizing.

### Prioritizing High-Impact Papers (CRITICAL)

**Always prioritize influential, highly-cited papers from reputable authors and top venues.** Quality matters more than quantity in literature reviews.

#### Citation Count Thresholds

Use citation counts to identify the most impactful papers:

| Paper Age | Citation Threshold | Classification |
|-----------|-------------------|----------------|
| 0-3 years | 20+ citations | Noteworthy |
| 0-3 years | 100+ citations | Highly Influential |
| 3-7 years | 100+ citations | Significant |
| 3-7 years | 500+ citations | Landmark Paper |
| 7+ years | 500+ citations | Seminal Work |
| 7+ years | 1000+ citations | Foundational |

#### Journal and Venue Tiers

Prioritize papers from higher-tier venues:

- **Tier 1 (Always Prefer):** Nature, Science, Cell, NEJM, Lancet, JAMA, PNAS, Nature Medicine, Nature Biotechnology
- **Tier 2 (Strong Preference):** High-impact specialized journals (IF>10), top conferences (NeurIPS, ICML for ML/AI)
- **Tier 3 (Include When Relevant):** Respected specialized journals (IF 5-10)
- **Tier 4 (Use Sparingly):** Lower-impact peer-reviewed venues

#### Author Reputation Assessment

Prefer papers from:
- **Senior researchers** with high h-index (>40 in established fields)
- **Leading research groups** at recognized institutions (Harvard, Stanford, MIT, Oxford, etc.)
- **Authors with multiple Tier-1 publications** in the relevant field
- **Researchers with recognized expertise** (awards, editorial positions, society fellows)

#### Identifying Seminal Papers

For any topic, identify foundational work by:
1. **High citation count** (typically 500+ for papers 5+ years old)
2. **Frequently cited by other included studies** (appears in many reference lists)
3. **Published in Tier-1 venues** (Nature, Science, Cell family)
4. **Written by field pioneers** (often cited as establishing concepts)
