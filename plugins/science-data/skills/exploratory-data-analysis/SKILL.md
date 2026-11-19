---
name: exploratory-data-analysis
description: "Perform bounded, local exploratory analysis of explicitly supported scientific files. Use for redacted CSV/TSV/JSON profiles; optional NumPy, HDF5, FASTA/FASTQ, and basic image metadata inspection; missingness/leakage audits; outlier and transformation sensitivity; and rigorous EDA report scaffolds. Other domain formats are reference-only and unknown formats fail closed."
disable-model-invocation: true
---

# Exploratory Data Analysis

Bounded, deterministic, local exploratory data profiling for scientific datasets, auditing tabular distributions, missingness, target leakage, and metadata without leaking raw payloads or executing unsafe macros.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Safety Boundary**: Treat all input files as untrusted. Never use `pickle`, `joblib`, dynamic `eval`, or shell execution. Tools enforce hard ceilings on file size, row count, and output bytes.
2. **Privacy & Redaction**: Never print raw identifiers, full sequence strings, or sensitive row payloads. Output aggregate distributions and masked summaries.
3. **No Automatic Destructive Edits**: EDA reports observations; it never automatically deletes outliers, imputes missing values, or overwrites raw data without human verification.
4. **Distinguish Association from Causation**: Surface statistical correlations and missingness patterns without asserting mechanistic or clinical causality.

---

## Bundled CLI Tool Suite (`scripts/`; run from your project directory)

| Analysis Task | Command | Focus |
|---|---|---|
| **Tabular Profile** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/exploratory-data-analysis/scripts/tabular_profile.py" data.csv --output profile.json` | Schema, types, quantiles, null counts |
| **Missingness & Leakage** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/exploratory-data-analysis/scripts/missingness_leakage_audit.py" data.csv --split-column split` | Missingness mechanisms, split leakage |
| **Distribution Sensitivity**| `python3 "${CLAUDE_PLUGIN_ROOT}/skills/exploratory-data-analysis/scripts/distribution_sensitivity.py" data.csv --column val` | Skewness, outliers, robust vs classical summaries |
| **Sequence Inspection** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/exploratory-data-analysis/scripts/sequence_inspector.py" seqs.fasta` | Streaming length, alphabet, GC content |
| **Image Metadata** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/exploratory-data-analysis/scripts/image_inspector.py" img.tiff` | Container/page metadata without pixel decode |
| **Full EDA Scaffold** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/exploratory-data-analysis/scripts/eda_analyzer.py" data.csv --output report.json` | Comprehensive multi-stage EDA report |

---

## Domain References

- [`references/general_scientific_formats.md`](references/general_scientific_formats.md) — Tabular (CSV/TSV/Parquet), array (NPY/NPZ/Zarr), hierarchical (HDF5/NetCDF).
- [`references/bioinformatics_genomics_formats.md`](references/bioinformatics_genomics_formats.md) — FASTA, FASTQ, SAM, BAM, VCF, BED, GFF profiling.
- [`references/microscopy_imaging_formats.md`](references/microscopy_imaging_formats.md) — TIFF, OME-TIFF, DICOM, NIfTI container inspection.
- [`references/chemistry_molecular_formats.md`](references/chemistry_molecular_formats.md) — PDB, mmCIF, SDF, SMILES structure validation.
- [`references/proteomics_metabolomics_formats.md`](references/proteomics_metabolomics_formats.md) — mzML, mzIdentML, mass spectrometry formats.
- [`references/spectroscopy_analytical_formats.md`](references/spectroscopy_analytical_formats.md) — JCAMP-DX, NMR, UV-Vis, FTIR spectral series.

---

## Vault Integration

Downstream data audits, schema contracts, and feature distributions feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
