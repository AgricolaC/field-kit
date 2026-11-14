---
name: latex-posters
description: "Create professional research posters in LaTeX using beamerposter, tikzposter, or baposter. Support for conference presentations, academic posters, and scientific communication. Includes layout design, color schemes, multi-column formats, figure integration, and poster-specific best practices for visual communication."
disable-model-invocation: true
---

# LaTeX Research Posters

Design and compilation protocol for publication-grade conference posters in LaTeX using `tikzposter` (modern, block-based) and `beamerposter` (robust, multi-column), emphasizing 3-second readability, visual hierarchy, and 300 DPI figure integration.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Package Selection**:
   - `tikzposter`: Preferred default. Modern, clean block styling, built-in themes, intuitive column management.
   - `beamerposter`: Preferred when sharing styling or macros with a Beamer slide deck.
2. **Dimension Contract**: Verify conference requirements before layout authoring: standard sizes are ISO A0 ($84.1 \times 118.9$ cm) or US Standard ($36 \times 48$ in / $48 \times 36$ in).
3. **Visual Balance (60/40 Rule)**: Target 60% visuals (figures, schematics, charts) and 40% text. Keep total word count under 800 words. Reading distance is 1.5–2 meters: title $\ge 72$ pt, section headings $\ge 40$ pt, body text $\ge 24$ pt.
4. **Schematic Integration**: Generate vector or 300+ DPI raster schematics using [`science-viz:scientific-schematics`](../scientific-schematics/SKILL.md).

---

## Minimal TikZposter Template Pattern

```latex
\documentclass[25pt, a0paper, portrait]{tikzposter}
\title{Concise, Informative Title of the Study}
\author{Author One$^{1}$, Author Two$^{2}$}
\institute{$^{1}$Department, Institution; $^{2}$Laboratory, Institution}
\usetheme{Default}

\begin{document}
\maketitle

\begin{columns}
  \column{0.5}
  \block{Problem \& Motivation}{
    \textbf{Core Question:} What is the limiting mechanism?\\
    Brief bullet points outlining context, hypotheses, and objectives.
  }
  \block{Methodology \& Pipeline}{
    % Include high-resolution schematic
    \includegraphics[width=\linewidth]{figures/method_schematic.pdf}
  }

  \column{0.5}
  \block{Key Empirical Findings}{
    \includegraphics[width=\linewidth]{figures/primary_results.pdf}\\
    \textbf{Takeaway:} Observed $3.2\times$ throughput improvement.
  }
  \block{Conclusions \& Next Steps}{
    \begin{itemize}
      \item Validated deterministic boundary conditions.
      \item Code and data: \texttt{github.com/org/repo}
    \end{itemize}
  }
\end{columns}
\end{document}
```

---

## Reference Guides

- [`references/latex_poster_packages.md`](references/latex_poster_packages.md) — Comparison, syntax, and features of `tikzposter`, `beamerposter`, and `baposter`.
- [`references/poster_layout_design.md`](references/poster_layout_design.md) — Multi-column grids, visual reading flow, font sizing scales.
- [`references/poster_design_principles.md`](references/poster_design_principles.md) — Color theory, contrast, accessible palettes, and whitespace discipline.
- [`references/poster_content_guide.md`](references/poster_content_guide.md) — Section drafting, condensing paper text, and writing punchy conclusions.
- [`references/ai_graphics_for_posters.md`](references/ai_graphics_for_posters.md) — Resolution limits, aspect ratios, and visual generation parameters.
- [`references/compilation_and_quality_control.md`](references/compilation_and_quality_control.md) — `latexmk`, font embedding, PDF/X compliance, pre-print checklists.

---

## Vault Integration

Downstream poster abstracts, visual assets, and presentation summaries feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
