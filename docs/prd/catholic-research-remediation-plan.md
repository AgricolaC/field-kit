# Remediation PRD & Implementation Plan: Catholic Research Architecture

**Reviewer:** Adversarial Code Reviewer (Parent Agent)  
**Target:** Output of Sub-agent 1 (`Grafting Implementer`)  
**Date:** 2026-10-01  
**Status:** Ready for Sub-agent 2 Execution  

---

## 1. Adversarial Findings & Defect Analysis

### Defect 1: `bin/check-reachable` Failure (CRITICAL)
- **Root Cause:** 25 deferred skills (`disable-model-invocation: true`) across `research`, `science-math`, `science-sim`, `science-viz`, and `science-data` are missing from the transitive reachability graph starting from `AGENTS.md` and active router skills.
- **Affected Skills:**
  - `research`: `database-lookup`, `open-notebook`, `scientific-brainstorming`
  - `science-data`: `datalad`, `exploratory-data-analysis`
  - `science-math`: `optimize-for-gpu`, `pytorch-lightning`, `scikit-learn`, `shap`, `stable-baselines3`, `timesfm-forecasting`, `torch-geometric`, `transformers`, `umap-learn`
  - `science-sim`: `cantera`, `pennylane`, `pybamm`, `qiskit`, `what-if-oracle`
  - `science-viz`: `latex-posters`, `markdown-mermaid-writing`, `scientific-slides`, `scientific-visualization`, `scientific-writing`, `venue-templates`
- **Resolution:** In `plugins/core/skills/flow/SKILL.md` (On-ramp 9) and `AGENTS.md` (`## Research runtime`), explicitly reference each deferred skill using backticks (e.g. `` `database-lookup` `` or `` `science-math:scikit-learn` ``) so `check-reachable`'s transitive closure validates 100% clean.

### Defect 2: Stale `plugins/rigor` in `scripts/grok/install.sh` (MODERATE)
- **Root Cause:** Line 8 of `scripts/grok/install.sh` still declares `RIGOR_SRC="$REPO_ROOT/plugins/rigor"` and fails if missing (`[ -d "$RIGOR_SRC" ] || exit 2`).
- **Resolution:** Update `scripts/grok/install.sh` to reference `RESEARCH_SRC="$REPO_ROOT/plugins/research"` and install `research` instead of `rigor`.

### Defect 3: Peer References & Cross-Linking across New Skills (MINOR)
- **Root Cause:** Sibling skills within `science-viz` and `science-data` should reference their companion skills (e.g. `scientific-writing` linking to `science-viz:venue-templates`, `polars` linking to `science-data:dask`).
- **Resolution:** Ensure intra-plugin and inter-plugin cross references are formatted with standard field-kit markdown links.

---

## 2. Remediation Implementation Plan

### Task 1: Complete On-ramp 9 in `plugins/core/skills/flow/SKILL.md`
Update On-ramp 9 to comprehensively name all 47 grafted skills under categorized subsections:
1. Literature & Discovery (`paper-lookup`, `literature-review`, `citation-management`, `database-lookup`, `open-notebook`, `scientific-brainstorming`)
2. Epistemics & Critical Review (`hypothesis-generation`, `experimental-design`, `peer-review`, `scientific-critical-thinking`)
3. Mathematics, ML & Optimization (`sympy`, `statistical-analysis`, `statistical-power`, `statsmodels`, `pymc`, `scikit-learn`, `torch-geometric`, `pytorch-lightning`, `transformers`, `shap`, `umap-learn`, `stable-baselines3`, `timesfm-forecasting`, `optimize-for-gpu`, `uncertainty-and-units`)
4. Systems, Simulation & Dynamics (`networkx`, `simpy`, `fluidsim`, `cantera`, `pybamm`, `qiskit`, `pennylane`, `what-if-oracle`)
5. Scientific Visualization & Publishing (`matplotlib`, `seaborn`, `scientific-visualization`, `scientific-schematics`, `scientific-writing`, `scientific-slides`, `latex-posters`, `markdown-mermaid-writing`, `venue-templates`)
6. Data Engineering & Large-Scale Arrays (`polars`, `dask`, `zarr-python`, `datalad`, `exploratory-data-analysis`)

### Task 2: Update `AGENTS.md` Research Runtime Catalog
Under `## Research runtime`, enumerate the full backticked skill catalog for all 5 plugins so `check-reachable` resolves them immediately from root.

### Task 3: Patch `scripts/grok/install.sh`
Replace `RIGOR_SRC` with `RESEARCH_SRC` and point to `plugins/research`.

### Task 4: Run Verification Suite
Execute:
- `bin/check-reachable`
- `bin/check-routable`
- `bin/check-manifests`
- `bin/check-core`
- `bin/check-agent-rules`
