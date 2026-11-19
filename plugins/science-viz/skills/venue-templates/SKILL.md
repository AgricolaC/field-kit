---
name: venue-templates
description: "Author, format, and validate academic manuscripts for specific publication venues (Nature, Science, Cell Press, IEEE, ACM, NeurIPS, ICML, ICLR, CVPR, PNAS, Elsevier, Springer, PLOS, bioRxiv/arXiv). Access venue-specific LaTeX templates, word count and figure limits, section requirements, reference styles, and submission guidelines."
disable-model-invocation: true
---

# Publication Venue Templates

Venue-specific manuscript scaffolding, formatting audit, and LaTeX template configuration matching publisher constraints across major journals (Nature, Science, Cell, IEEE, ACM, PNAS) and ML/CS conferences (NeurIPS, ICML, ICLR, CVPR).

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Venue Specification Lock**: Never guess venue formatting. Query exact constraints (length ceilings, abstract limits, figure caps, reference styles) using `query_template.py`.
2. **Template Scaffolding**: Use verified official `.cls` / `.sty` / `.bst` templates stored in `assets/` rather than generic LaTeX articles.
3. **Format & Boundary Validation**: Audit character/word limits, mandatory sections (Ethics, Code/Data Availability, Broader Impacts), and citation formatting using `validate_format.py`.
4. **Anonymization Discipline**: For double-blind review venues (NeurIPS, ICML, CVPR), audit and strip author names, affiliations, repository links with identifying usernames, and explicit self-citations.

---

## Bundled CLI Tool Suite (`scripts/`; run from your project directory)

| Stage | Command | Action |
|---|---|---|
| **Query Requirements** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/venue-templates/scripts/query_template.py" --venue neurips` | Outputs page limits, font size, margin, and section requirements |
| **Scaffold Project** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/venue-templates/scripts/customize_template.py" --template nature_article.tex --output my_paper.tex --title "My Research"` | Customizes bundled LaTeX template with title and author metadata |
| **Validate Compliance** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/venue-templates/scripts/validate_format.py" --file paper.pdf --venue neurips-2026 --content-pages 9` | Inspects PDF page count, fonts, and metadata against venue presets |

---

## Reference Guides

- [`references/nature_science_style.md`](references/nature_science_style.md) — Word limits, bold opening paragraph style, methods formatting.
- [`references/cell_press_style.md`](references/cell_press_style.md) — Structured summary, STAR Methods table, key resources table.
- [`references/ml_conference_style.md`](references/ml_conference_style.md) — NeurIPS, ICML, ICLR, CVPR checklist, anonymization, supplementary rules.
- [`references/cs_conference_style.md`](references/cs_conference_style.md) — IEEE and ACM two-column templates, CCS concepts, copyright blocks.
- [`references/medical_journal_styles.md`](references/medical_journal_styles.md) — ICMJE, Lancet, NEJM, clinical trial registration, CONSORT diagrams.
- [`references/journals_formatting.md`](references/journals_formatting.md) — Elsevier, Springer, PLOS, PNAS manuscript structures.
- [`references/reviewer_expectations.md`](references/reviewer_expectations.md) — What reviewers in different venues specifically screen for.

---

## Vault Integration

Downstream venue guidelines, submission checklists, and camera-ready requirements feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
