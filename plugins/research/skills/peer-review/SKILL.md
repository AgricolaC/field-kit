---
name: peer-review
description: "Structured review for scientific manuscripts, empirical methodology, study protocols, bias/confounder audits, and evidence grading (GRADE, RoB 2). For code or PR diffs, use craft:code-review."
---

# Scientific Peer Review

Protocol for evidence-bounded, confidential, constructive peer review supporting an accountable human referee.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. Surface exact failure modes immediately.

---

## Confidentiality & Ethics Bounds

1. **Strict Local Processing**: Never upload unpublished manuscript text, figures, supplements, or reviews to external services, commercial AI APIs, or web searches without explicit journal/author authorization.
2. **Reviewer Disclosures**: Verify referee competence boundaries, conflicts of interest, and permitted AI assistance policies before reading submissions.
3. **Channel Separation**: Keep scientific comments to authors strictly separate from confidential comments to the editor (ethics concerns, conflicts, specialist requests).
4. **Human Accountability**: Output is an unsubmitted working draft. The assigned human referee retains sole accountability for review accuracy and final submission.

---

## Structured Review Workflow

| Stage | Action | Tool / Asset |
|---|---|---|
| **1. Intake & Authorization** | Verify permissions, conflicts of interest, and target venue AI policy | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/peer-review/scripts/validate_review_intake.py" intake.json` |
| **2. Reporting Guidelines** | Select and audit applicable guideline checklist (CONSORT, STROBE, PRISMA) | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/peer-review/scripts/select_reporting_guidelines.py" profile.json` |
| **3. Claim–Evidence Mapping** | Map central claims to data, tables, figures, and uncertainty | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/peer-review/scripts/validate_claim_evidence.py" claim_matrix.csv` |
| **4. Statistics & Reproducibility** | Audit design-analysis alignment, multiplicity, power, and data/code availability | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/peer-review/scripts/audit_statistics_reproducibility.py" stats.json` |
| **5. Citation Consistency** | Audit manuscript citations against reference metadata | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/peer-review/scripts/audit_citations.py" manuscript.md refs.csv` |
| **6. Draft Scaffold Generation** | Generate confidential review template with major/minor critique headings | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/peer-review/scripts/generate_review_scaffold.py" intake.json -o review.md` |
| **7. Quality & Tone Linting** | Verify channel separation, placeholder absence, and actionable language | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/peer-review/scripts/lint_review.py" review.md` |

---

## Comment Anatomy (Five Required Fields)

Every substantive major and minor comment should state:
- **Location**: Specific section, page, paragraph, or figure/table reference.
- **Observation**: Objective description of what was reported or omitted.
- **Criterion**: The scientific, statistical, or reporting standard applied.
- **Impact**: Why the issue affects interpretation, validity, or reproducibility.
- **Action**: Proportionate, bounded revision request (clarification, reanalysis, limitation note, or new data).

---

## Local Verification Tool Index

All CLIs are local, deterministic, and dependency-free:
- `scripts/validate_review_intake.py`: Scope, authorization, and policy validator.
- `scripts/select_reporting_guidelines.py`: Reporting guideline checklist selector and coverage auditor.
- `scripts/validate_claim_evidence.py`: Claim-to-evidence alignment matrix validator.
- `scripts/audit_statistics_reproducibility.py`: Statistical methods and reproducibility checklist auditor.
- `scripts/audit_citations.py`: Pandoc citation syntax and reference consistency checker.
- `scripts/generate_review_scaffold.py`: Generates private Markdown review drafts.
- `scripts/lint_review.py`: Checks channel separation, professional tone, and actionability.
- `"${CLAUDE_PLUGIN_ROOT}/skills/peer-review/scripts/lint_causal_claims.py"`: Lints Markdown for causal/associational claim overreach (`python3 "${CLAUDE_PLUGIN_ROOT}/skills/peer-review/scripts/lint_causal_claims.py" draft.md`).

---

## References

- [`references/validity-and-bias.md`](references/validity-and-bias.md): Claim deconstruction, inferential targets, bias/confounder screening, logical fallacies, GRADE, and Cochrane RoB 2 grading.
- [`references/ethical_review_practice.md`](references/ethical_review_practice.md): COPE/ICMJE ethical review standards, confidentiality, and AI policies.
- [`references/reporting_standards.md`](references/reporting_standards.md): Major reporting guidelines (CONSORT, PRISMA, ARRIVE, STROBE).
- [`references/statistical_reproducibility.md`](references/statistical_reproducibility.md): Statistics, p-value interpretation, multiplicity, and power critique.
- [`references/common_issues.md`](references/common_issues.md): Recurrent manuscript defects and constructive repair strategies.

---

## Downstream Handoffs

- Source ingestion: [`vault:ingest`](../../../vault/skills/ingest/SKILL.md)
- Concept synthesis: [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens)
