# PRD & Technical Spec: Catholic Research Architecture & K-Dense Integration

**Version:** 1.0.0  
**Status:** Approved for Implementation  
**Related ADR:** [ADR-0023](../adr/0023-catholic-research-architecture.md)

---

## 1. Problem Statement

field-kit's cognition workbench (`core`), execution playbooks (`craft`), and memory layer (`vault`) lack terminal execution depth for mathematical derivation, deep learning research, statistical modeling, simulation, and literature synthesis. 

The previous placeholder `rigor` plugin was shallow (6 theoretical skills with no scripts or concrete API retrieval contracts). Conversely, importing all 181 skills from `k-dense-ai/scientific-agent-skills` causes context bloat and degrades `core:flow` routing.

## 2. Product Objectives

1. **Top-Tier Procedural Coverage (45 Skills):** Curate and graft 45 proven scientific, mathematical, simulation, and publishing skills tailored to computational research (ML/AI, PoliTO, complex systems, GRE/academic rigor).
2. **Modular Multi-Plugin Partitioning:** Distribute the skills across 5 distinct plugins so operators can toggle capabilities on/off according to project requirements.
3. **Zero-Token Idle Footprint:** All non-core research plugins remain `off` until summoned or enabled in project profiles, preserving context windows.
4. **Dual-Harness Interoperability:** Support `k-dense-byok` (Kady) on `localhost:3000` as a visual lab notebook and execution environment while preserving Antigravity + field-kit as the primary paired coding harness.

---

## 3. Skill Architecture: The 45 Curated Skills

### Plugin A: `research` (Core Literature & Epistemics) — [ACTIVE]
1. `paper-lookup`: 18 scholarly APIs (PubMed, arXiv, Semantic Scholar, OpenAlex, etc.) with silent-200 failure guards.
2. `literature-review`: 7-phase systematic review pipeline conforming to PRISMA 2020.
3. `citation-management`: BibTeX extraction, CrossRef resolution, deduplication, and verification.
4. `database-lookup`: 80 public databases with query contracts and count reconciliation.
5. `hypothesis-generation`: Falsifiable hypotheses, rival generation, and HARKing prevention.
6. `experimental-design`: Fisher randomization, blocking, and fractional factorial design.
7. `peer-review`: Adversarial manuscript critique and epistemic grading.
8. `scientific-critical-thinking`: Methodological flaw detection and unstated assumption extraction.
9. `scientific-brainstorming`: Structured exploratory research framing.
10. `open-notebook`: Reproducible research logs and provenance capture.

### Plugin B: `science-math` (Mathematics, Statistics & ML Theory) — [OFF by default]
11. `sympy`: Symbolic algebra, calculus, matrix decompositions, and exact equations.
12. `statistical-analysis`: Parametric/non-parametric tests, effect sizes, and diagnostics.
13. `statistical-power`: Power calculations, sample size determination, and minimum detectable effects.
14. `statsmodels`: Generalized linear models (GLM), time-series (ARIMA/SARIMAX), and econometric modeling.
15. `pymc`: Bayesian inference, probabilistic programming, and MCMC diagnostics.
16. `scikit-learn`: Classical ML estimators, cross-validation, and pipeline design.
17. `torch-geometric`: Graph Neural Networks (GNN), message passing, and graph datasets.
18. `pytorch-lightning`: Structured deep learning loops, multi-GPU scaling, and checkpoints.
19. `transformers`: Hugging Face architecture customization, fine-tuning, and inference.
20. `shap`: Shapley additive explanations, feature importance, and game-theoretic interpretability.
21. `umap-learn`: Manifold approximation, topological data analysis, and non-linear embedding.
22. `stable-baselines3`: Reinforcement learning algorithms (PPO, SAC, TD3) and gym environments.
23. `timesfm-forecasting`: Time-series foundation models and zero-shot forecasting.
24. `optimize-for-gpu`: CUDA kernel profiling, memory-bandwidth tuning, and mixed-precision sanity checks.
25. `uncertainty-and-units`: Physical units conversion, dimensional analysis, and error propagation.

### Plugin C: `science-sim` (Complex Systems, Networks & Dynamics) — [OFF by default]
26. `networkx`: Complex network topology, centrality metrics, and community detection.
27. `simpy`: Process-based discrete-event simulation for queueing and systems dynamics.
28. `fluidsim`: Numerical fluid dynamics and PDE integration.
29. `cantera`: Chemical kinetics, thermodynamics, and transport processes.
30. `pybamm`: Physics-based electrochemical battery degradation modeling.
31. `qiskit`: Quantum circuits, statevector simulation, and quantum algorithms.
32. `pennylane`: Hybrid quantum-classical optimization and variational quantum circuits.
33. `what-if-oracle`: Counterfactual sensitivity analysis and perturbation testing.

### Plugin D: `science-viz` (Visualization, Publishing & LaTeX) — [OFF by default]
34. `matplotlib`: Publication-ready 2D plotting with explicit style hierarchies.
35. `seaborn`: Statistical distributions, categorical facets, and joint plots.
36. `scientific-visualization`: Visual hierarchy, color-blind accessible palettes, and chart junk minimization.
37. `scientific-schematics`: Conceptual architectures and biological/system flowcharts.
38. `scientific-writing`: Journal prose structuring, evidence-tracing, and unslop integration.
39. `scientific-slides`: Slide deck layout and presentation visuals.
40. `latex-posters`: High-resolution conference poster templates.
41. `markdown-mermaid-writing`: Mermaid diagram integration in documentation.
42. `venue-templates`: Journal-specific styling (Nature, IEEE, ACM, Science, Cell).

### Plugin E: `science-data` (Scientific Arrays & Distributed Data) — [OFF by default]
43. `polars`: Lightning-fast Arrow-native dataframe query planning.
44. `dask`: Scalable out-of-core computing for arrays and dataframes.
45. `zarr-python`: Compressed, chunked N-dimensional array persistence.
46. `datalad`: Git-annex dataset tracking and reproducible data pipelines.
47. `exploratory-data-analysis`: Systematic data profiling and missingness auditing.

---

## 4. Integration with `core:flow`

`core:flow` is updated with a dedicated entry on-ramp:
- **On-ramp 9: Literature, Science & Theory (Evidence-Driven):**
  - Literature & Citations: `research:literature-review` $\rightarrow$ `research:paper-lookup` $\rightarrow$ `research:citation-management`
  - Mathematics & Modeling: `science-math:sympy` $\rightarrow$ `science-math:statsmodels` $\rightarrow$ `science-math:pymc`
  - Systems & Simulation: `science-sim:simpy` $\rightarrow$ `science-sim:networkx` $\rightarrow$ `vault:meadows-systems-dynamics`
  - Downstream Knowledge Ingestion: Feeds `10_Literature/` and `20_Concepts/` via `vault:ingest-deep` and `vault:ahrens-smart-notes`.

---

## 5. BYOK GUI Co-Runtime Specification

- **Location:** `.scratch/vendor/k-dense-byok/`
- **Execution Script:** `node start.mjs --no-browser`
- **Services:**
  - Backend API: port 8000
  - Next.js Web Frontend: port 3000
- **Operational Protocol:**
  - Run as background service when deep exploratory sessions or GUI lab notebook interactions are desired.
  - Exported outputs (Markdown notes, BibTeX, figures) drop into `field-kit` or `Obsidian Vault` workflows.
