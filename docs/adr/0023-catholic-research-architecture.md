# ADR-0023: Catholic Research Architecture — K-Dense Skill Modularization & BYOK Co-Runtime

- **Status:** Proposed (Under Grilling)
- **Date:** 2026-10-01
- **Deciders:** Berk, Antigravity

## Context

field-kit has historically focused on software craft (`craft`), metacognition (`core`), and personal knowledge compounding (`vault`). Rigor was handled via a shallow, placeholder plugin (`rigor`, 6 skills, currently disabled).

Analysis of K-Dense AI's repositories (`scientific-agent-skills` with 181 skills and `k-dense-byok` with the Kady full-stack agent) reveals high-signal procedural knowledge and benchmark dominance (CompBioBench #2). However, two hazards exist:
1. **Context Contamination:** Wholesale importing 181 skills causes severe router degradation and massive token inflation (180-way competition on every prompt turn).
2. **Under-scoping:** Grafting only 6 skills leaves out vast capabilities in computational mathematics, deep learning, statistical modeling, simulation, and scientific publishing that align with active pursuits (PoliTO, ML/AI theory, complex systems).

## Decision

1. **45-Skill Curated Corpus:** Extract the top 45 domain-general and STEM-theoretical skills from K-Dense into modular, decoupled plugins.
2. **Modular Multi-Plugin Partitioning:** Group the 45 skills into 5 distinct plugins:
   - `research` (ON): Upstream literature, scholarly APIs, citation pipelines, hypothesis formulation, falsification.
   - `science-math` (OFF by default): Symbolic mathematics (`sympy`), Bayesian MCMC (`pymc`), statistics (`statsmodels`, `statistical-analysis`), ML theory (`scikit-learn`, `shap`, `umap-learn`, `torch-geometric`, `transformers`, `stable-baselines3`, `optimize-for-gpu`).
   - `science-sim` (OFF by default): Complex systems, discrete-event simulation (`simpy`), network dynamics (`networkx`), differential equations / PDE modeling (`fluidsim`, `cantera`, `pybamm`).
   - `science-viz` (OFF by default): Publication-grade charts, LaTeX posters, schematics, slides (`matplotlib`, `seaborn`, `scientific-visualization`, `latex-posters`, `scientific-slides`, `venue-templates`).
   - `science-data` (OFF by default): High-performance arrays, dataframes, distributed pipelines (`polars`, `dask`, `zarr-python`, `datalad`, `exploratory-data-analysis`).
3. **Zero-Token Shelf Discipline:** By keeping `science-math`, `science-sim`, `science-viz`, and `science-data` marked `off` in local configuration until explicitly enabled or invoked by name, zero token overhead is added to daily routing turns.
4. **Co-Runtime Architecture with BYOK GUI:** `k-dense-byok` (Kady) is maintained as a companion execution harness running on `localhost:3000`/`localhost:8000` for deep exploratory sessions, while `field-kit` remains the cognitive and process scaffold in Antigravity.

## Consequences

- Replaces the retired `rigor` plugin completely.
- Expands field-kit's capabilities from pure software engineering to full academic & scientific inquiry.
- Preserves context window economics and `core:flow` routing efficiency.
