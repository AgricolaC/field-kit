# 0029 — Empirical Model & Effort Tier Governance

**Status:** Superseded by ADR-0030 — 2026-11-03

## Context

field-kit provides a multi-harness cognitive substrate across Claude Code, Codex, and Google Antigravity. When multi-agent workflows execute (such as `core:swarm-orchestrator` worktree swarms, adversarial code reviews in `craft:code-review`, or deep architecture design in `craft:codebase-design`), coordinators previously delegated tasks without deterministic model or reasoning effort guidance. In practice, tasks either blindly inherited the parent model or guessed model assignments without grounding in empirical benchmark data.

Furthermore, inference-time reasoning models exhibit stark behavioral divergence across effort levels:
- Efficient architectures (such as GPT-6 Luna) experience a severe "Reasoning Cliff" when dropped below high effort (dropping from 91.6% down to 63.6% on GPQA Diamond when unguided).
- Extreme reasoning effort (`Max`) on routine, bounded tasks induces an "Overthinking Trap" (second-guessing schemas, speculative generality, and degraded instruction-following).
- Heavyweight frontier models (Gemini 4 Argon and GPT-6.1 Sol) share near-identical pricing ($2/M prompt, $10/M completion, $0.10 cache read) and capabilities (~95–96% GPQA Diamond, ~166–168 ECI), but exhibit asymmetric specializations: Argon excels at structural systems architecture and scientific rigor (#1 SciCode at 0.618, lowest hallucination rate at 15.0%), whereas Sol excels at procedural test generation, multi-file imperative bug resolution, and AIME-level execution.

## Decision Drivers

- **Deterministic Enforcement over Prompt Persuasion:** Behavioral model routing, effort tiers, and failovers must be locked via executable CLI tools and strict JSON schemas, not vague chat instructions.
- **Fail-Closed Safety:** Never silently downgrade reasoning effort tiers or drop `target.options` when unsupported by a provider harness.
- **Human Operator Sovereignty:** When a primary Tier 1 model is rate-limited or unavailable, halt and escalate to the operator rather than silently failing over across provider accounts.
- **Two-Tier Author/Reviewer Separation:** Fast, high-velocity models (Gemini 3.8 Flash) may author bounded code fixes, but a Tier 1 or Tier 2 reviewer must sign off on the net diff before integration.
- **Dual-Intent Deadlock Resolution:** Reviewer disagreements are adjudicated on concrete caller blast radius and test evidence under `[BLOCK]` vs `[ADVISE]`, never model majority vote.

## Decision

Establish a 3-tier power and effort architecture, enforced via `plugins/core/skills/flow/scripts/resolve-power-tier` and referenced across `core:flow` and `core:swarm-orchestrator`:

### 1. Power Tiers & Model Allocations

| Power Tier | Allowed Models & Efforts | Target Workloads |
| :--- | :--- | :--- |
| **Tier 1 (High Power)** | • `GPT-6.1-Sol (xHigh / Max)`<br>• `Gemini 4 Argon (High)` | **Axis 1 (Architecture & Seam Design)**, **Axis 3 (SOTA Trajectory)**, deep mathematical/scientific modeling, and high-stakes adversarial tie-breaking. |
| **Tier 2 (Medium Power)** | • `GPT-6.1-Sol (Medium / High)`<br>• `Gemini 4 Argon (Low / Medium)`<br>• `Gemini 3.8 Flash (High)`<br>• `GPT-6 Luna (Max)` | **Axis 2 (Implementation & TDD Loops)**, red-green verification, and whole-repository build/CI audits (`Luna Max`). |
| **Tier 3 (Low Power)** | • `Gemini 3.8 Flash (Medium)`<br>• `GPT-6 Luna (xHigh)` | **Turn 0 Reconnaissance**, `scripts/inventory` scanning, git churn mapping, subagent brief generation (<1,000 tokens), and diff scrubbing. |

### 2. Operational Invariants

1. **Effort Clamping:**
   - `GPT-6 Luna` is clamped to `xHigh` or `Max` only. Running Luna at `Low` or `Medium` is strictly prohibited.
   - `Gemini 3.7 Flash` is deprecated; all fast recon and patch tasks route to `Gemini 3.8 Flash`.
2. **Fail-Closed Options Contract:**
   - Reasoned effort settings must be declared in `target.options` (`{"reasoningEffort": "..."}` or `{"effort": "..."}`). If a harness or tool rejects `target.options`, fail closed immediately.
3. **Fail-Stop Operator Gate:**
   - If a Tier 1 model encounters rate limits or downtime, the orchestrator halts and prompts the human operator before switching provider families.
4. **Dual-Intent Review Adjudication:**
   - Disagreements between Argon (Axis 1) and Sol (Axis 2) are categorized into `[BLOCK]` vs `[ADVISE]` and adjudicated on caller blast radius and test execution. If unresolved, present diff alternatives to the operator.
5. **Model Registry Maintenance:**
   - Model and reasoning effort tiers are hand-maintained in `plugins/core/scripts/lib/model_governance.py` (`MODEL_REGISTRY`). Automated periodic benchmark cache refresh is not implemented.

## Consequences

- **Positive:** Coordinators deterministically select cost-optimal, capability-matched models for every subagent; prevents the Luna reasoning cliff and the Sol overthinking trap; protects token budgets.
- **Negative:** Requires subagent spawn templates to pass structured `target.options`.
- **Neutral:** No existing harness skills are removed; all models remain available in their respective power tiers.
