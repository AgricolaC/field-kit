---
name: markdown-mermaid-writing
description: "Guidelines and best practices for creating clear, consistent, and maintainable Markdown documentation with integrated Mermaid diagrams. Use for READMEs, technical documentation, architectural specs, and API documentation."
disable-model-invocation: true
---

# Markdown & Mermaid Technical Writing

Standards and linting rules for authoring clean, semantic Markdown documentation and robust Mermaid diagrams across GitHub, Antigravity, and Obsidian renderers.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Semantic Markdown**: Use strictly nested headings (`#` -> `##` -> `###`, never skip levels). Use fenced code blocks with language identifiers. Use GitHub Flavored Markdown (GFM) tables, task lists, and alerts (`> [!NOTE]`, `> [!WARNING]`).
2. **Supported Mermaid Dialects**: In Antigravity and GitHub renderers, use supported types: `flowchart TD/LR`, `sequenceDiagram`, `stateDiagram-v2`, `classDiagram`, `erDiagram`, `xychart-beta`. Avoid experimental dialects (e.g., gitGraph, mindmap, timeline) that fail in strict renderers.
3. **Escaping Node Labels**: To prevent syntax parse errors, always wrap labels containing parentheses, brackets, or colons in quotes: `A["Step (Init)"] --> B["Process: Ready"]`. Avoid raw HTML inside nodes.
4. **Direction & Subgraphs**: Flowcharts must explicitly specify direction (`flowchart TD` or `flowchart LR`). Group logical subsystems into `subgraph SubsystemName ... end`.

---

## Quick Reference Pattern

````markdown
# Architecture Overview

Brief, high-signal description of subsystem boundaries and contracts.

```mermaid
flowchart LR
    subgraph ClientLayer ["Client Layer"]
        CLI["CLI Tool (`bin/agy`)"]
        UI["Web Dashboard"]
    end

    subgraph ServiceLayer ["Kernel Subsystem"]
        Router["`core:flow` Router"]
        Engine["Execution Engine"]
    end

    CLI --> Router
    UI --> Router
    Router --> Engine
```

> [!NOTE]
> All inter-process communication follows deterministic JSON-lines schemas.
````

---

## Reference Guides

- [`references/markdown_style_guide.md`](references/markdown_style_guide.md) — Formatting rules, typography, headings, tables, callouts, and accessibility.
- [`references/mermaid_style_guide.md`](references/mermaid_style_guide.md) — Diagram patterns, syntax gotchas, styling, themes, and complex layouts.

---

## Vault Integration

Downstream documentation patterns, architectural specs, and visual system diagrams feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
