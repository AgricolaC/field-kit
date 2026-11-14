# Source Modality 5: Session Traces & Incident Post-Mortems

Operational protocol for extracting deterministic agent skills, guardrails, and invariants from session transcripts, failed trajectories, and post-mortem incident logs.

---

## 1. Trigger & Scope

Use when:
- An agent session produced a severe defect, infinite looping deadlock, hallucinated command, or silent regression.
- Multiple agents diverged during a task, requiring manual human intervention.
- A post-mortem incident analysis identifies a repeatable cognitive failure pattern.

Watch for the 5 primary friction signals during execution:
1. **Tool/Flag Discovery Loops:** Agent executes repeated low-level shell trial-and-error discovery that should be encapsulated in a deterministic script.
2. **Environment Setup Traps:** Commands fail due to path escaping, environment quirks, missing directory prerequisites, or unhandled exit codes.
3. **Ambiguous Internal APIs:** Speculative assumptions or recurring parameter errors against undocumented internal seams.
4. **Repeated User Corrections:** Operator repeatedly intervenes to redirect decisions, clarify unstated constraints, or patch prompts.
5. **Brittle Workarounds:** Premature completion claims where tests, edge cases, or verification criteria were bypassed or mocked.

---

## 2. Invariants for Trace Extraction

1. **Named Artifact Bar:** Never distill a rule without the concrete failing transcript, diff, or stack trace that produced it (per `AGENTS.md` and `learnings.md` Invariant 1).
2. **Transcript Pruning:** Drop conversational chatter, intermediate tool output noise, and benign turns. Isolate the exact decision branch where divergence began.
3. **Mechanical Guard Over Prose:** If the failure was a missed command or bad flag, author an executable gate in `bin/` or `scripts/`, not a lecture in prose.
4. **Zero Self-Diagnosis Fluff:** Do not record speculative psychological theories (*"the agent was confused"*); document the exact structural missing constraint.

---

## 3. The 4-Stage Trace Extraction Workflow

```
[Session Transcript / Incident] ──> Stage 1: Pinpoint Turning Point & Prune Trace
                                         │
                                         ▼
                                    Stage 2: Classify Failure Seam
                                         │
                                         ▼
                                    Stage 3: Reproduce with Failing Baseline Subagent
                                         │
                                         ▼
                                    Stage 4: Inject Invariant / Gate & Audit
```

### Stage 1: Pinpoint Turning Point & Prune Trace
1. Locate the transcript JSONL or session log (e.g., `<appDataDir>/brain/<id>/.system_generated/logs/transcript.jsonl`).
2. Search backwards from the incident to find the first turn where the agent selected an invalid path.
3. Extract:
   - The user prompt / input that triggered the step.
   - The agent's thinking / reasoning block.
   - The tool call and resulting failure.

### Stage 2: Classify Failure Seam
Categorize into one of three structural forms:
- **Mechanical Slip:** Agent ran a forbidden command or omitted a required validation command $\to$ Add a shell hook or CLI gate in `bin/`.
- **Negative Boundary Slip:** Agent edited a file outside scope or made assumptions about unverified state $\to$ Author a 1–3 line negative invariant.
- **Output Shape Slip:** Agent emitted narrative when JSON/Markdown schema was required $\to$ Provide a positive schema template.

### Stage 3: Reproduce with Failing Baseline Subagent
1. Run a fresh subagent on the isolated scenario without the new invariant.
2. Verify the baseline agent reproduces the exact same failure mode.
3. If the baseline does not reproduce the error, refine the pressure prompt until failure is reliably observed.

### Stage 4: Inject Invariant / Gate & Audit
1. If the failure applies across multiple skills:
   - Add to `plugins/core/hooks/` or machine-wide guardrails.
   - If a repeating pattern across multiple sessions, record in `learnings.md` citing the failing artifact.
2. If the failure belongs to a specific skill:
   - Update the target skill's `SKILL.md` (keeping $\le 150$ lines).
   - Verify with `bin/check-manifests` and `bin/check-agent-rules`.
