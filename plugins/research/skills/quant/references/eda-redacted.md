# Redacted Local Exploratory Data Analysis (EDA) Lens

Bounded, deterministic, local profiling of tabular and supported scientific files without leaking raw cell payloads, subject identifiers, or full filesystem paths.

## Safety & Redaction Invariants

1. **Untrusted Input Boundary**: Never use `pickle`, `joblib`, dynamic `eval`, or shell execution. All scripts enforce hard ceilings on input bytes (`--max-bytes`, max 512 MiB) and rows (`--max-rows`, max 1,000,000), bound file access to `--root`, and reject symlinks.
2. **Privacy by Default**: Raw cell values, sequence text, EXIF/OME-XML strings, and full paths are never emitted. Pass `--reveal-identifiers` only when sanitized column names are safe to expose.
3. **Fail Closed**: Unknown or unsupported file formats fail closed rather than guessing.
4. **Observation Only**: Profiling never deletes outliers, imputes missing values, or mutates source data.
5. **No Premature Cutoffs**: Profile empirical distributions and reliable vs. classical sensitivity before setting thresholds or choosing transformations.

## Verified CLI Tool Suite (`../scripts/`)

All scripts are stdlib-only (optional `numpy`/`h5py` only for `.npy`/`.npz`/`.h5` containers). All flags match `--help`:

```bash
# 1. Redacted CSV/TSV schema, types, quantiles, and null rates
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/tabular_profile.py" data.csv --root . --output profile.json

# 2. Missingness mechanisms and group/entity/time split leakage audit
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/missingness_leakage_audit.py" data.csv --root . \
  --entity-column subject_id --split-column split --time-column timestamp --output leakage.json

# 3. Classical vs. reliable summary and outlier/skew sensitivity on numeric columns
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/distribution_sensitivity.py" data.csv --root . --column val --output sensitivity.json

# 4. Multi-format bounded EDA dispatcher (CSV/TSV/JSON/NPY/NPZ/HDF5/FASTA/FASTQ/PNG/JPEG/TIFF)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/eda_analyzer.py" data.csv --root . --format markdown --output eda_report.md

# 5. Capability inspection & specialized container inspectors
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/capability_manifest.py" list
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/sequence_inspector.py" seqs.fasta --root . --output seq_profile.json
python3 "${CLAUDE_PLUGIN_ROOT}/skills/quant/scripts/image_inspector.py" img.tiff --root . --output img_meta.json
```

## Profiling Checklist Before Modeling

1. Inspect schema, row counts, and explicit missing-value codes (`--missing-token`).
2. Audit entity overlap and temporal overlap across train/validation/test splits (`missingness_leakage_audit.py`).
3. Compare mean/SD against median/IQR/MAD (`distribution_sensitivity.py`) before choosing parametric vs. non-parametric tests.
4. Record file SHA-256, bounds applied (`--max-rows`, `--max-bytes`), and truncation warnings in provenance output.
