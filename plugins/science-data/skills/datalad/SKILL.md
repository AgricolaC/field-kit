---
name: datalad
description: "Retrieve, version, and publish scientific datasets with DataLad and git-annex, and capture computational provenance with datalad run, rerun, and containers-run. Use when cloning or fetching data from OpenNeuro, DANDI, datasets.datalad.org, or any DataLad dataset; when a file in a dataset reads as a broken symlink or a small pointer instead of real data; when an analysis needs a machine-readable record of how each output was produced so it can be re-executed; or when publishing a dataset to siblings such as a GitHub repository plus a storage remote. Also use to decide between DataLad and plain Git for a data-carrying repository."
disable-model-invocation: true
---

# DataLad

Data management layer over Git and git-annex providing decentralized dataset tracking, on-demand content retrieval, and reproducible computational provenance (`datalad run` / `datalad rerun`).

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Pointers vs Data Awareness**: Freshly cloned datasets contain Git metadata and symlink pointers. Data bytes do not exist locally until retrieved via `datalad get <path>`.
2. **Explicit Computational Provenance**: Never run unrecorded ad-hoc scripts on raw data. Wrap transformations with `datalad run -i <inputs> -o <outputs> -m "message" "python script.py"` to generate deterministic audit trails.
3. **Drop Unneeded Payloads**: Free disk space when processing large public corpora by dropping file content with `datalad drop <path>` while preserving dataset tree integrity.
4. **Subdataset Hierarchy**: Nest modular subdatasets using `datalad install -d . -s <url> <subdataset_dir>` to isolate data lineages.

---

## Core Command Workflow

```bash
# 1. Clone lightweight dataset metadata (no large bytes downloaded yet)
datalad clone https://github.com/OpenNeuroDatasets/ds000001.git

# 2. Fetch specific payloads on demand
datalad get ds000001/sub-01/anat/sub-01_T1w.nii.gz

# 3. Execute analysis with complete provenance capture
datalad run \
  -i "sub-01/anat/sub-01_T1w.nii.gz" \
  -o "derivatives/brain_mask.nii.gz" \
  -m "Compute skull-stripped mask for sub-01" \
  "python3 scripts/extract_mask.py sub-01/anat/sub-01_T1w.nii.gz derivatives/brain_mask.nii.gz"

# 4. Drop downloaded raw file content when analysis is complete
datalad drop ds000001/sub-01/anat/sub-01_T1w.nii.gz
```

---

## Reference Guides

- [`references/data-access.md`](references/data-access.md) — Cloning, on-demand retrieval (`get`), content removal (`drop`), and subdataset traversal.
- [`references/provenance.md`](references/provenance.md) — Capturing execution graphs (`run`, `rerun`), container integration (`containers-run`).
- [`references/publishing.md`](references/publishing.md) — Configuring sibling remotes (S3, OSF, GIN, GitHub) and publication workflows.

---

## Vault Integration

Downstream provenance records and dataset lineage summaries feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
