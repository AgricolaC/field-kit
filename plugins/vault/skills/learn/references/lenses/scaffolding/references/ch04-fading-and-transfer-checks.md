# Chapter 4: Fading Schedules & Authentic Transfer Checks

## Core Idea
A scaffold is a temporary bridge, not a permanent foundation. Instructional scaffolding without systematic **fading** produces artificial performance gains that collapse during unassisted examinations. Fading schedules establish concrete mathematical thresholds for withdrawing agent support, culminating in authentic, timed transfer checks.

---

## 1. The Fading Rule ($N=2$ Consecutive Successes)

Assistance ceiling is adjusted deterministically across problem categories:

1. **Category Ceiling Initialization**: When entering an unfamiliar topic, the assistance ceiling starts at Tier 3 or Tier 4.
2. **Consecutive Success Accounting**:
   * One isolated success: Ceiling remains at Tier $K$.
   * Two consecutive independent successes at Tier $K$: Ceiling is demoted to $\max(0, K-1)$.
3. **The Terminal Tier (Tier 0)**: Once the ceiling reaches Tier 0 (Mirror), the agent is prohibited from providing cues, method hints, or setups for that problem class.

---

## 2. Authentic Transfer Checks (ETS & PoliTO Conditions)

Once a problem category reaches Tier 0, the operator must undergo an **Authentic Transfer Check** before the category is marked mastered:

1. **Zero-Assistance Condition**: The agent responds only to verify final correctness or mark incorrect. No intermediate dialogue.
2. **Authentic Time Pressure**:
   * GRE Quantitative Reasoning: Hard 105-second limit per question (average test pace: 20 questions in 35 minutes).
   * PoliTO Written Derivation: Bounded scratchpad time limit.
3. **Physical Tooling Constraints**:
   * No scratchpad formatting assistance from the AI.
   * On-screen calculator restricted strictly to ETS basic 4-function operations (square root allowed; no scientific/graphing features).

---

## 3. Regression Recovery Protocol

If an operator fails an Authentic Transfer Check:
1. **Immediate Reset**: Reset the assistance ceiling for that sub-topic to **Tier 2 (Method Anchor)**.
2. **Error Logging**: Log the specific failure mode in the pursuit error ledger:
   * Classify error: Computational Slip, Misread Constraint, Time-Panic Guess, or Invariant Blindspot.
3. **Re-climb the Ladder**: Require two consecutive independent correct solutions at Tier 2 and Tier 1 before re-attempting the transfer check.

---

## 4. Integration with Vault Pursuits

* **GRE Quant Sprint (`30_Academic Operations/GRE/PURSUIT.md`)**:
  * Track active ceilings across ETS categories: Arithmetic, Algebra, Geometry, Data Analysis.
  * Use `awa.html` and static error ledgers to record problem IDs and fading tiers.
* **PoliTO Exam Sprint**:
  * Track proof and derivation ceilings across course syllabi.
  * Require Tier 0 blind derivations before exam day.
