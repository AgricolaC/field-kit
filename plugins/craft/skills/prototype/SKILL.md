---
name: prototype
description: "When a design or UI question needs a runnable spike before writing a spec."
---

# Kent Beck Throwaway Spike & Prototype Protocol

A prototype is **disposable code engineered to answer a singular hypothesis**. The question decides the architecture.

---

## 0. The output is a decision, not code

Name the hypothesis before writing anything, as something an afternoon can falsify. "The plugin API exposes a pre-render hook that fires synchronously" is a hypothesis. "This will be useful and fast" is not — it cannot come back false.

The spike ends in one word:

- **GO** — the hypothesis held, under evidence you can point at.
- **KILL** — it did not. This is a success, and the cheapest one available: an invalid idea eliminated in hours instead of months.
- **PARK** — the experiment could not run. Say what blocked it and what would unblock it, or this becomes a KILL wearing a softer word.

Throw the code away in every case. The decision is the artifact.

---

## 1. Branch Selection (Logic vs UI)

Select the target branch family based on the core question being tested:

- **Logic / State Spike** (`LOGIC.md`): Focus on state machines, transitions, and algorithmic loops.
  - Construct a single, self-contained HTML/TypeScript file with interactive triggers and guided boundary cases.
  - Exercise state machine boundaries that are difficult to reason through on paper.
- **UI / Visual Spike** (`UI.md`): Focus on look, feel, and visual hierarchy.
  - Implement 3 distinct UI variations within a single route or component island.
  - Provide an on-screen switcher bar or URL query parameter (`?variant=a|b|c`) for rapid live evaluation.

---

## 2. Sandbox Isolation & Timeboxing

1. **Cleanroom Sandbox**:
   - Confine backend and logic spikes to `.scratch/spike_<slug>/`.
   - Confine framework and UI spikes to an ephemeral git worktree (`git worktree add .worktrees/spike_<slug> -b spike/<slug>`).
2. **Fixed Timebox**:
   - Limit spike exploration to **30–60 minutes**. When the timebox expires, summarize the findings and transition to production engineering.
3. **In-Memory State**:
   - Keep state strictly in-memory or in mock fixtures to evaluate behavior without persistence overhead.

---

## 3. Surface State & Insight Extraction

1. **Surface the State**:
   - Render the complete state machine payload after every user action (logic) or variant switch (UI) to maintain observability.
2. **Insight Extraction**:
   - Record the definitive answer and trade-offs in the design plan, issue tracker, or idea record.
3. **Fresh-Context Production Implementation**:
   - Implement production features from scratch using test-first cycles (`craft:tdd`) and double-locked contracts in the primary branch.
   - Clean up scratch artifacts and remove the spike worktree (`git worktree remove .worktrees/spike_<slug>`).

---

## 4. Discipline Alignment

| Engineering Goal | Standard Practice |
|---|---|
| **Production Feature** | Author test-first via `craft:tdd` with strict contract assertions in primary workspace. |
| **Architectural Spike** | Confine exploration to `.scratch/` or worktree with a 30-60 min timebox. |
| **Validated Insight** | Extract architectural findings into documentation and rebuild cleanly test-first. |

---

## Reference Specs
- [Logic Spike Details](LOGIC.md)
- [UI Spike Details](UI.md)
