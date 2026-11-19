---
name: scientific-brainstorming
description: "Facilitates evidence-aware scientific ideation with independent generation, structured discussion, explicit assumptions, transparent evaluation, adversarial review, and decision logs. Use for early-stage research brainstorming or prioritizing candidate directions; hand off empirical validation, study design, ethics or regulatory review, and clinical questions to appropriate experts or skills."
disable-model-invocation: true
---

# Scientific Brainstorming

Evidence-aware research ideation protocol combining independent divergence, structured assumption logging, adversarial stress-testing, and multi-criteria prioritization.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. Surface exact failure modes immediately.

---

## Operating Protocol

1. **Independent Divergence**: Generate ideas individually before group or AI exposure to prevent cognitive anchoring and production blocking.
2. **Explicit Epistemic Categorization**: Label every generated item strictly as an `idea`, `assumption`, `prediction`, `located evidence`, or `decision`.
3. **Transparent Evaluation**: Rank ideas across explicitly defined, non-monolithic criteria (e.g., plausibility, tractability, novelty, falsifiability).
4. **Adversarial Stress-Testing**: Explicitly generate failure modes, fatal counter-evidence, and unstated auxiliary assumptions before selecting directions.
5. **Human Accountability**: Ideation produces candidate proposals, never validated findings, ethical approvals, or clinical advice.

---

## 5-Phase Session Workflow

Run bundled scripts from your project directory:

| Phase | Action | Script / Artifact |
|---|---|---|
| **1. Session Scaffolding** | Define scope, participants, criteria, and decision boundary | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/scientific-brainstorming/scripts/session_scaffold.py" --session-id SB-01 --title "Topic" --question "Research question?" --participant P1 --output session.json` |
| **2. Independent Generation** | Collect unanchored candidate directions and hypotheses | Record into session ideas registry |
| **3. Structured Evaluation** | Score candidates across defined criteria weights | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/scientific-brainstorming/scripts/evaluate_matrix.py" scores.csv --config criteria.json` |
| **4. Adversarial Red-Teaming** | Identify fatal flaws, rival explanations, and confounders | Hand off candidate to [`research:hypothesis-generation`](../hypothesis-generation/SKILL.md) |
| **5. Decision Logging & Validation** | Archive decisions, rationale, and minority dissents | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/scientific-brainstorming/scripts/validate_register.py" session.json` |

---

## Scripts in `scripts/`

All scripts are local, deterministic, and dependency-free:
- `session_scaffold.py`: Generates structured JSON schema for ideation sessions.
- `evaluate_matrix.py`: Evaluates weighted decision matrices with sensitivity checks.
- `validate_register.py`: Validates schema integrity, provenance, and completeness of decision registers.

---

## References

- [`references/facilitation_workflows.md`](references/facilitation_workflows.md) — Detailed phase-by-phase facilitation mechanics and session records.
- [`references/brainstorming_methods.md`](references/brainstorming_methods.md) — Brainwriting, SCAMPER, TRIZ, and morphological analysis adapted for science.
- [`references/idea_evaluation.md`](references/idea_evaluation.md) — Multi-criteria decision analysis, pairwise ranking, and uncertainty intervals.
- [`references/responsible_ai.md`](references/responsible_ai.md) — Guardrails and cognitive bias mitigations for AI-assisted ideation.
- [`references/sources.md`](references/sources.md) — Empirical evidence base on group ideation and cognitive bias mitigation.

---

## Vault Integration

Downstream ideation logs, candidate directions, and prioritized research roadmaps feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
