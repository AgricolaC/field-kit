---
name: hypothesis-generation
description: "Formulate evidence-bounded scientific questions, candidate hypotheses, rival explanations, causal or associational claims, discriminating predictions, measurements, and preregistration-ready analysis plans. Use when turning observations or preliminary findings into transparent, testable research plans without treating hypotheses as facts."
disable-model-invocation: true
---

# Scientific Hypothesis Generation

Protocol for formulating evidence-bounded candidate hypotheses, discriminating predictions, rival explanations, and preregistration analysis plans.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. Surface exact failure modes immediately.

---

## Core Epistemic Boundaries

1. **Hypotheses are Proposals, Not Findings**: Never present a candidate mechanism, pattern, or hypothesis as established evidence.
2. **Correlation is Not Causation**: Never infer causal effects from association, temporal order, or predictive model accuracy alone.
3. **No HARKing (Hypothesizing After Results are Known)**: Distinguish confirmatory tests from post-hoc exploratory observations. Preserve original predictions and timestamp plans before outcome inspection.
4. **Safety & Ethics Gates**: Stop at human, animal, biosafety, dual-use, or privacy boundaries. Maintain data privacy; never paste sensitive unpublished data into external services.

---

## 6-Phase Generation Workflow

1. **State the Observation & Frame the Question**:
   - Write observed phenomenon with data provenance, unit of analysis, and uncertainty.
   - Frame answerable question using domain-appropriate structures (PICO, PECO, or construct-context-outcome).
2. **Establish Dated Evidence Boundary**:
   - Search literature across primary sources; record queries, databases, and cutoff dates.
   - Use `assets/evidence_ledger_template.csv` and audit with `scripts/audit_evidence_ledger.py`.
3. **Generate Competing Rivals**:
   - Formulate multiple rival accounts: measurement artifacts, confounding, selection bias, colliders, reverse causation, or competing mechanisms.
4. **Declare Causal Estimands & Identification**:
   - Separate associational from causal targets.
   - For causal claims, specify target population, intervention/comparator, and identification assumptions.
   - Run lexical linting: `python3 "${CLAUDE_PLUGIN_ROOT}/skills/hypothesis-generation/scripts/lint_causal_claims.py" draft.md`.
5. **Derive Discriminating Predictions & Controls**:
   - Define observables where rival hypotheses make conflicting predictions.
   - Specify positive and negative controls (negative controls must share bias pathways without activating the target mechanism).
   - Validate matrix: `python3 "${CLAUDE_PLUGIN_ROOT}/skills/hypothesis-generation/scripts/validate_prediction_matrix.py" matrix.csv`.
6. **Operationalize Measurement & Preregister**:
   - Map constructs to calibrated instruments: `python3 "${CLAUDE_PLUGIN_ROOT}/skills/hypothesis-generation/scripts/check_operationalization.py" checklist.json`.
   - Freeze the analysis plan and generate scaffold: `python3 "${CLAUDE_PLUGIN_ROOT}/skills/hypothesis-generation/scripts/generate_preregistration_scaffold.py" record.json -o prereg.md`.

---

## Local Verification Tool Index

All CLIs are local, deterministic, and dependency-free:

| Task | Asset | Command |
|---|---|---|
| Hypothesis-record schema | `assets/hypothesis_record_template.json` | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/hypothesis-generation/scripts/validate_hypothesis_schema.py" record.json` |
| Measurement checklist | `assets/operationalization_template.json` | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/hypothesis-generation/scripts/check_operationalization.py" checklist.json` |
| Prediction/rival matrix | `assets/prediction_rival_matrix_template.csv` | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/hypothesis-generation/scripts/validate_prediction_matrix.py" matrix.csv` |
| Claim-language lint | Annotated Markdown | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/hypothesis-generation/scripts/lint_causal_claims.py" draft.md` |
| Falsification/controls | `assets/falsification_controls_template.json` | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/hypothesis-generation/scripts/check_falsification_controls.py" controls.json` |
| Evidence/source audit | `assets/evidence_ledger_template.csv` | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/hypothesis-generation/scripts/audit_evidence_ledger.py" ledger.csv boundary.json` |
| Preregistration scaffold | `assets/preregistration_scaffold_template.md` | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/hypothesis-generation/scripts/generate_preregistration_scaffold.py" record.json -o prereg.md` |

---

## References

- [`references/concepts_and_workflow.md`](references/concepts_and_workflow.md) — Object model, strong inference, and hypothesis lifecycle.
- [`references/causal_inference_and_claims.md`](references/causal_inference_and_claims.md) — Causal estimands, DAGs, and identification risks.
- [`references/experimental_design_patterns.md`](references/experimental_design_patterns.md) — Design, controls, measurement, and multiplicity.
- [`references/preregistration_and_open_science.md`](references/preregistration_and_open_science.md) — Preregistration, Registered Reports, and transparent reporting.
- [`references/tool_reference.md`](references/tool_reference.md) — CLI schemas, validation codes, and examples.

---

## Vault Integration

Downstream candidate hypotheses, prediction matrices, and literature notes feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
