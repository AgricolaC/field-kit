# Common Identifier Formats & Resolution

Different databases use different identifier systems. If a query fails, the identifier format may be wrong.

## Identifier Quick Reference

| Identifier | Format | Example | Used by |
|---|---|---|---|
| UniProt accession | 6 or 10 alphanumeric characters | `P04637` (TP53), `A0A024RBG1` | UniProt, STRING, AlphaFold, Reactome mapping |
| Ensembl gene ID | `ENSG###########` | `ENSG00000141510` | Ensembl, Open Targets, GTEx |
| NCBI Gene ID | Integer | `7157` (TP53) | NCBI Gene, GEO, DisGeNET, HPO |
| HGNC ID | `HGNC:#####` | `HGNC:11998` | Monarch |
| PubChem CID | Integer | `2244` (aspirin) | PubChem |
| ZINC ID | `ZINC` + 15 digits | `ZINC000000000053` (aspirin) | ZINC |
| ENA Project | `PRJEB` + digits | `PRJEB40665` | ENA |
| ENA Run | `ERR` + digits | `ERR1234567` | ENA |
| ENA Experiment | `ERX` + digits | `ERX1234567` | ENA |
| ENA Sample | `ERS` + digits | `ERS1234567` | ENA |
| ChEMBL ID | `CHEMBL####` | `CHEMBL25` (aspirin) | ChEMBL |
| Reactome stable ID | `R-HSA-######` | `R-HSA-109581` | Reactome |
| HP term | `HP:#######` | `HP:0001250` (seizure) | HPO (URL-encode colon as %3A) |
| MONDO disease | `MONDO:#######` | `MONDO:0007947` | Monarch |
| GO term | `GO:#######` | `GO:0008150` | QuickGO, Gene Ontology |
| dbSNP rsID | `rs########` | `rs334` | dbSNP, GWAS Catalog, gnomAD |
| GENCODE ID | `ENSG###.##` (versioned) | `ENSG00000139618.17` | GTEx (requires version suffix) |

## Identifier Resolution Workflows

When a database doesn't recognize an identifier, convert it using these workflows:

- **Genes**: Symbol (e.g. "TP53") → look up in **NCBI Gene** (esearch by symbol) → get NCBI Gene ID → convert to Ensembl ID via **Ensembl** `/xrefs/symbol/homo_sapiens/{symbol}`, or to UniProt accession via **UniProt** search (`gene_exact:{symbol} AND organism_id:9606`).
- **Compounds**: Name → **PubChem** `/compound/name/{name}/cids/JSON` → get CID → convert to ChEMBL ID via **UniChem** or **ChEMBL** molecule search. If name lookup fails, try SMILES, InChIKey, or CAS number.
- **Variants**: rsID (e.g. "rs334") works directly in **dbSNP**, **ClinVar**, **GWAS Catalog**, **gnomAD**. For genomic coordinates, use **Ensembl** VEP for consequence annotations (`CADD=1` for live `cadd_phred`) and **RegulomeDB** for noncoding regulatory rank.
- **Diseases**: Name → **Open Targets** or **Monarch** search → get EFO or MONDO ID → use in downstream queries.

## POST-Only APIs

These databases require HTTP POST and will not work with GET-only tools. Use `curl` via shell:

| Database | Why POST needed | Example |
|---|---|---|
| Open Targets | GraphQL endpoint | `curl -X POST -H "Content-Type: application/json" -d '{"query":"..."}' https://api.platform.opentargets.org/api/v4/graphql` |
| gnomAD | GraphQL endpoint | `curl -X POST -H "Content-Type: application/json" -d '{"query":"..."}' https://gnomad.broadinstitute.org/api` |
| RummaGEO | POST-only enrichment | `curl -X POST -H "Content-Type: application/json" -d '{"genes":["..."]}' https://rummageo.com/api/enrich` |
| GDC/TCGA | Complex filter queries | `curl -X POST -H "Content-Type: application/json" -d '{"filters":...}' https://api.gdc.cancer.gov/ssms` |
| SEC EDGAR | Requires User-Agent header | `curl -H "User-Agent: YourApp you@email.com" https://efts.sec.gov/LATEST/search-index?q=...` |
