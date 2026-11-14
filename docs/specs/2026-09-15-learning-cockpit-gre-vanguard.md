# Learning Cockpit (GRE Vanguard Module) — System Specification [SUPERSEDED]

**Date:** 2026-09-15  
**Status:** SUPERSEDED / RETIRED by ADR-0014 (Option 0 + `awa.html`)  
**Governing ADR:** [`docs/adr/0014-learning-cockpit-architecture.md`](../adr/0014-learning-cockpit-architecture.md)  
**Parent Pursuit:** [`30_Academic Operations/GRE/PURSUIT.md`](file:///Users/berkcalisir/Documents/Obsidian%20Vault/30_Academic%20Operations/GRE/PURSUIT.md)

---

> [!CAUTION]
> **Specification Retired on 2026-09-15**:
> This multi-page Next.js web application specification was retired during architectural review and throwaway spike analysis (`craft:prototype`).
> 
> **Rationale for Retirement:**
> 1. **Resource Preservation for Quant Deficit (H5)**: The baseline diagnostic revealed a severe 10–13 point deficit in Quantitative Reasoning (15/20, scaled 157–160 vs. required 170 zero-defect target), with Data Analysis at 66.7%. Scaffolding a full Next.js App Router project would consume 15–20 hours of runway during an active 6-week study sprint without touching the test's highest-stakes gap.
> 2. **Spike Invalidation**: The automated Antigravity evaluation seam hypothesis was unproven (the spike was hardcoded, without live agent invocation or valid schema enforcement).
> 3. **The Static File Solution**: 100% of the authentic test conditioning needed for AWA (plain textarea with `spellcheck="false"` and 30:00 timer) is achieved via a single ~35-line static file (`30_Academic Operations/GRE/awa.html`), eliminating all framework dependencies, node_modules, and web server maintenance.
> 4. **Canonical PDF Priority**: Verbal RC, TC/SE, and Quant practice remain anchored in canonical official ETS PDFs (`resources/`), evaluated against canonical logic frameworks (`vault:powerscore-verbal-logic` and `vault:ets-math-invariants`).
