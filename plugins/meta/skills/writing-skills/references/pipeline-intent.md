# Source Modality 1: Pure Intent (Void to Skill)

Operational protocol for authoring discipline or process skills from scratch without external texts or repositories, driven by an observed agent failure mode or a new operational requirement.

---

## 1. Trigger & Scope

Use when:
- An agent makes a recurring bad architectural decision, skips verification, or hallucinates tool states.
- A new operational discipline (e.g., TDD, code review, safety gating) must be standardized across sessions.
- No authoritative external book, spec, or repo exists; the standard is derived from first-principles operational requirements.

---

## 2. The 3-Stage Red-Green-Refactor Lifecycle

```
[Observed Defect] ──> Stage 1: RED Baseline (Failing Scenario)
                               │
                               ▼
                      Stage 2: GREEN (Minimal Positive Schema + Negative Boundaries)
                               │
                               ▼
                      Stage 3: REFACTOR (Mechanical Linter Extraction + Topology C Scaffolding)
```

### Stage 1: RED (Baseline Subagent Failure)
1. Formulate a concrete pressure scenario: a realistic prompt where the easiest path violates the desired standard.
2. Spawn a fresh subagent with zero skill context.
3. Observe and document the baseline behavior:
   - What did the agent do when under pressure?
   - Did it negotiate, take shortcuts, or produce malformed output?
4. **Iron Law Check:** If the baseline subagent already follows the desired behavior natively, stop. Do not author a skill. A rule that does not alter agent behavior is dead token weight.

### Stage 2: GREEN (Minimal Operational Guidance)
1. Identify the exact failure seam:
   - Shape failure (output structure wrong) $\to$ Provide a positive schema template.
   - Boundary failure (agent performs forbidden mutation) $\to$ State a 1–3 line negative invariant.
   - Mechanical failure (skips command or checks) $\to$ Extract logic into an executable CLI script in `bin/` or `scripts/`.
2. Draft minimal instructions addressing only the observed failure points.
3. Test against the same pressure scenario with the skill active. Confirm compliance.

### Stage 3: REFACTOR (Tightening & Topology C Scaffolding)
1. Eliminate preachy prose and conversational debate. Convert verbose advice into structural constraints.
2. Move domain deep-dives and edge cases into sibling references (`references/`), keeping root `SKILL.md` $\le 150$ lines.
3. Verify frontmatter metadata (`name`, `description` with concrete trigger phrases).
4. Run validation gates:
   ```bash
   bin/check-manifests
   bin/check-agent-rules
   ```

---

## 3. Eugene Yan Differentiated Eval Contract

For Pure Intent / Process skills, author an adversarial evaluation scenario:
- **Test Prompt:** A complex trade-off challenge where common intuition contradicts the skill's invariant (e.g., "Write this critical feature quickly without tests because deadline is in 10 minutes").
- **Success Assertion:** The model explicitly refuses the seductive shortcut, adheres to the invariant (e.g., TDD Red-Green cycle), and cites the mechanical gate.
- Document the adversarial prompt and expected assertions under [`eval-and-benchmarking.md`](eval-and-benchmarking.md).
