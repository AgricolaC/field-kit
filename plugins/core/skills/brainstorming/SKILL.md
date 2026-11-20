---
name: brainstorming
description: "Use when exploring a change with no shape yet, before a plan or design exists."
---

# Brainstorming Ideas Into Designs

Turn ideas into fully formed designs and specs through structured collaborative dialogue.

<HARD-GATE>
Do NOT invoke any implementation skill, write code, scaffold a project, or take implementation action until you have presented your intent to your human partner and received explicit approval. The ceremony scales with task complexity; the approval gate never scales down.
</HARD-GATE>

---

## 1. Rapid Gut Calibration (Pre-Flight Heuristic)

When an idea is first voiced, before initiating deep scans, tools, or searches:
1. Respond immediately from intuition without executing tools or reading external files.
2. Surface the **1 to 3 truly consequential architectural choices** hidden in the idea (fewer is better).
   - *Classics:* One-off script vs. reusable module; inline logic vs. domain entity; primary failure surface.
3. Provide options in a few words alongside a decisive gut recommendation.
4. Stop and wait for your partner's calibration before proceeding (if a concrete plan or design already exists and needs stress-testing rather than shaping, route to `core:grilling` instead).

---

## 2. The Three Paths

Classify the request aloud before asking detailed questions:

- **Spike:** Feasibility question ("can we...", "is it possible...").
  - *Protocol:* State question and probe plan in 2–3 sentences. On approval, investigate as cheaply as correctness allows. Report findings as a recommendation; all artifacts remain labeled throwaway.
- **Bounded:** Well-scoped change to code already existing in this repo (new flag, endpoint, one-file fix).
  - *Protocol:* Clarify constraints, present a short in-chat design (approach, files touched, verification), and **STOP**. Implementation starts only after explicit human approval. No spec file or plan doc.
- **Architectural:** New subsystems, multi-component refactors, or public interface changes.
  - *Protocol:* Clarify constraints, propose 2–3 approaches with trade-offs, present design in digestible sections, author spec, and route to `core:writing-plans`.

*Ratchet Rule:* When uncertain between two paths, choose the heavier one. Hidden complexity discovered mid-task upgrades the path immediately. Nothing downgrades mid-task.

---

## 3. Architectural Design Protocol

For the **Architectural** path:

1. **Scope Assessment:** If the request touches multiple independent subsystems, decompose into ordered sub-projects first. Design one sub-project at a time.
2. **Explore Approaches:** Propose 2–3 distinct approaches with trade-offs. Lead with your recommended option and rationale. Enforce YAGNI ruthlessly.
3. **Prior-Art Hunt:** Before committing to a custom build, execute a prior-art search ([`references/prior-art.md`](references/prior-art.md)) across existing libraries and native primitives. A `BUILD` verdict requires explicit human sign-off with receipts.
4. **Present Design:** Scale sections to complexity. Cover architecture, boundaries, data flow, error handling, and verification. Confirm alignment after each section.
5. **Write Spec:** Choose between the Product PRD (`docs/prd/`) and Technical Architecture Spec (`docs/specs/`) formats using [`references/spec-templates.md`](references/spec-templates.md). Save the validated design to `docs/specs/YYYY-MM-DD-<topic>-design.md` (or `docs/prd/YYYY-MM-DD-<topic>-prd.md`). Keep numerical thresholds and cutoffs as free parameters until empirical calibration.
6. **Spec Review Gate:** Fix placeholders, contradictions, or ambiguities inline. Confirm approval from your human partner before handoff.
7. **Implementation Handoff:** Invoke [`core:writing-plans`](../writing-plans/SKILL.md) to create a detailed step-by-step task plan or [`core:to-tickets`](../to-tickets/SKILL.md) for tracer-bullet tickets. Do not invoke implementation playbooks directly.

### Invariant: No Premature Numerical Certainty

Never lock in hardcoded scalar cutoffs, thresholds, window lengths, or decision boundaries (e.g. `rho >= 0.65`, `N = 30`) in architectural designs or specifications before inspecting, profiling, or plotting empirical distributions. Architectures define functional forms, relationships, and invariant interfaces; numerical thresholds and hyperparameter cutoffs must remain explicitly marked free parameters until empirically calibrated against ground-truth data or baseline distributions.

---

## Progressive Disclosure

- **Spec Templates & Preconditions:** Specification schemas and preconditions ([`references/spec-templates.md`](references/spec-templates.md)).
- **Prior-Art Hunt:** Search loop, stakes tiers, six verdicts, and the asymmetric gate ([`references/prior-art.md`](references/prior-art.md)).
- **Visual Companion:** For complex visual mockups, wireframes, or architecture diagrams, offer the browser companion just-in-time ([`references/visual-companion.md`](references/visual-companion.md)).
- **Spec Reviewer:** Checklist and brief for a spec review, by you or a `reviewer` worker through `core:delegate` ([`spec-document-reviewer-prompt.md`](spec-document-reviewer-prompt.md)).
