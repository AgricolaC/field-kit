---
name: scientific-writing
description: "Author, structure, review, and refine scientific manuscripts and technical reports. Use for IMRaD manuscript drafting, abstract writing, evidence and claim auditing, journal formatting compliance, reporting guidelines (CONSORT, PRISMA, ARRIVE, STROBE), reference checking, and authorship integrity."
disable-model-invocation: true
---

# Scientific Writing

Manuscript authoring, structural verification, and evidence-auditing framework enforcing IMRaD architecture, discipline reporting standards (CONSORT, PRISMA, ARRIVE, STROBE), and factual claim provenance.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **IMRaD Architecture & Section Boundaries**:
   - *Introduction*: Funnel from broad domain problem $\to$ specific gap $\to$ exact research question/contribution.
   - *Methods*: Sufficient detail for exact experimental replication; declare materials, parameters, statistical tests.
   - *Results*: Factual reporting of data with effect sizes and uncertainty intervals; zero speculative interpretation.
   - *Discussion*: Contextualize findings against literature, state mechanistic hypotheses, address fatal limitations.
2. **Claim Auditing (Associational vs Causal)**: Distinguish observational correlation from causal mechanism. Every empirical sentence must link to data in Results or an external DOI. Run `audit_claims.py`.
3. **Reporting Guidelines Compliance**: Select the mandatory checklist (e.g. PRISMA for reviews, STROBE for observational studies) via `select_reporting_guidelines.py`.
4. **Reference & Authorship Verification**: Audit reference completeness and duplicate DOIs using `check_references.py`. Verify CRediT contributor taxonomy using `validate_authorship.py`.

---

## Bundled CLI Tool Suite (`scripts/`; run from your project directory)

| Stage | Command | Purpose |
|---|---|---|
| **Scaffold Manuscript** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/scientific-writing/scripts/scaffold_manuscript.py" --output-dir paper/ --document-id draft-01 --study-design randomized_trial` | Generates compliant manuscript directory & frontmatter |
| **Lint Manuscript** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/scientific-writing/scripts/lint_manuscript.py" paper/manuscript.md` | Audits passive voice overload, jargon, and section completeness |
| **Audit Claims** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/scientific-writing/scripts/audit_claims.py" paper/manuscript.md paper/claims.csv paper/source_manifest.json` | Flags unreferenced assertions and causal overreach |
| **Check References** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/scientific-writing/scripts/check_references.py" paper/source_manifest.json` | Validates identifier syntax and duplicate entries in a local source manifest |
| **Reporting Guideline** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/scientific-writing/scripts/select_reporting_guidelines.py" select --study-design randomized_trial` | Outputs relevant equator-network reporting checklist |
| **Authorship Audit** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/scientific-writing/scripts/validate_authorship.py" authors.json` | Validates CRediT roles, affiliations, and conflict disclosures |

---

## Reference Guides

- [`references/imrad_structure.md`](references/imrad_structure.md) — Structural guide for Introduction, Methods, Results, Discussion sections.
- [`references/writing_principles.md`](references/writing_principles.md) — Precision, conciseness, cutting academic boilerplate, active vs passive voice.
- [`references/evidence_workflow.md`](references/evidence_workflow.md) — Evidence ledgers, claim provenance, and linking results to raw data.
- [`references/reporting_guidelines.md`](references/reporting_guidelines.md) — Overview of EQUATOR Network guidelines (CONSORT, PRISMA, ARRIVE, STROBE).
- [`references/authorship_ai_confidentiality.md`](references/authorship_ai_confidentiality.md) — ICMJE authorship criteria, CRediT roles, AI disclosure policies.
- [`references/figures_tables.md`](references/figures_tables.md) — Caption drafting, standalone readability, and table formatting.
- [`references/journal_policies.md`](references/journal_policies.md) — Data availability statements, code sharing policies, preprint servers.

---

## Vault Integration

Downstream manuscript sections, literature ledgers, and peer review feedback feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
