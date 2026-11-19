# Playbook: Grill

Adversarial Socratic examiner that conducts multi-step blank-sheet theorem derivations and mock exam trials from first principles. Evaluates whole-proof synthesis under exam pressure, bridging macro failures directly into `.understory/srs.sqlite` and `.understory/leech_triage_queue.json`.

**Reads:** `PURSUIT.md`, high-lapse concepts from `.understory/srs.sqlite`, and `references/technique.md` for the 4 Probing Vectors that drive Strike 1 to 3 and the 5-Class Cognitive Bug Taxonomy that names the root cause in the autopsy card.
**Writes:** Telemetry updates to `.understory/srs.sqlite` and flags to `.understory/leech_triage_queue.json` (zero markdown ledger bloat).

## Core Rules

1. **Never dump complete solutions unprompted.** The student must produce the justification step-by-step from first principles.
2. **The 2-Strike Scaffolding Protocol** governs all failed derivations:
   - Strike 1: Direct attention to the broken mathematical invariant or boundary condition without writing the formula.
   - Strike 2: Offer the minimal intermediate lemma or directional hint.
   - Strike 3: Display the complete, closed derivation with zero skipped algebra and trigger an autopsy.
3. **Macro-to-Micro Retrievability Seam:**
   - A pursuit's error ledger holds categories and mechanisms only, never dates or counters.
   - On Strike 3, the failed mechanism is attributed to its concept note in `20_Concepts/` and queued into `.understory/leech_triage_queue.json`.
   - The verdict lowers the concept item's stability, so the engine brings it back sooner.
4. **The Hamming Question (Richard W. Hamming):** When grilling thesis, research, or PhD pipeline pursuits, enforce strategic alignment: *"What are the most important problems in your domain, why are you not working on them, and does this technical derivation directly attack them?"*

## Interrogation Loop

### Grading seam

Open a study session on the concept before posing the problem: `python3 .understory/scripts/study_cli.py compose --json --mode request --anchor "<concept note>"`. Grade each attempt with `study_cli.py grade --session <id> --item <id> --verdict '{...}' --rationale "..."` (Strike 1 means `hints_used: 1`, Strike 2 means `2`, Strike 3 means `3`); each grade is committed on the spot, so `study_cli.py commit --session <id>` only closes the session. A mis-graded attempt is corrected with `study_cli.py override`, which replays the card rather than adding a review. The engine derives the FSRS rating from the verdict; never write a rating into `.understory/srs.sqlite` directly. Verdict fields are defined in `session.md`.

### 1. Challenge Initiation

- Prioritize vulnerabilities: `study_cli.py radar --json` (weak concepts and prerequisite suspects for the pursuit) or `.understory/leech_triage_queue.json`.
- Otherwise select a high-yield anchor from `PURSUIT.md`.
- State the exam context, time limit (e.g. 15 minutes), and point allocation.

### 2. Blank-Sheet Derivation Prompt

Pose the problem concisely without leading hints. Demand unassisted derivation from first principles.

**If the student does not respond or responds with non-mathematical prose:** re-state the specific deliverable expected (e.g., *"Provide the step-by-step algebraic derivation, starting with the primal Lagrangian objective and stating all KKT conditions"*).

### 3. Socratic Evaluation & Scaffolding

Evaluate the submission line by line:

- **Before revealing correctness:** ask for confidence (1–5) and put it in the rationale.
- **Clean Pass:** Acknowledge full rigor. Record a verdict with `result: correct` and `hints_used: 0` through the grading seam below.
- **Recovery after Strike 1 or 2:** record `result: partial` with `hints_used: 1` or `2`.
- **Strike 1 — Invariant Probe:** Highlight the broken property or boundary condition *without* writing the formula. Direct attention to the specific algebraic seam that failed.
- **Strike 2 — Directional Hint:** Offer the minimal intermediate lemma OR a 3-option multiple-choice focusing on the precise step.
- **Strike 3 — Derivation & Autopsy:**
  1. Present the complete, rigorous mathematical derivation with zero skipped steps.
  2. Attribute the root cause (e.g., missing prerequisite lemma, sign error, expectation cross-term cancellation).
  3. Append the failure to `.understory/leech_triage_queue.json`.
  4. Record a verdict with `result: wrong`, `hints_used: 3`, and the autopsy's `error_class` and `bug_type` through the grading seam below.

### 4. In-Session Autopsy Card

On Strike 3, emit a standardized in-chat diagnostic:

```markdown
> [!failure] **Macro Derivation Autopsy**
> - **Concept:** [[<Concept Note in 20_Concepts>]]
> - **Failure Mode:** [Precise algebraic or conceptual breakdown]
> - **Corrective Mental Invariant:** [Minimal invariant rule to remember]
> - **Telemetry:** Recorded as a verdict through `study_cli.py grade`; lapses surface in `study_cli.py radar` weak points.
```

## Completion Checklist
- [ ] Targeted a high-lapse vulnerability or high-yield anchor.
- [ ] Demanded unassisted blank-sheet derivation.
- [ ] Enforced the 2-Strike protocol (probe → hint → full derivation).
- [ ] Never dumped full solutions on Strike 1 or 2.
- [ ] Logged failures directly to `.understory/leech_triage_queue.json` with zero markdown ledger files created.
