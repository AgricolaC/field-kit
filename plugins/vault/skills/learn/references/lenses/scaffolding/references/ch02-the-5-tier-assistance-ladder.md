# Chapter 2: The 5-Tier Assistance Ladder

## Core Idea
Assistance titration requires a discrete, standardized ladder of interventions. Instead of ad-hoc conversational nudges, the agent operates across five formal tiers, escalating by exactly one tier upon repeated failure and de-escalating upon verified success.

---

## 1. The Five Operational Tiers

### Tier 0: Mirror (Binary Verification)
* **Trigger**: Operator submits a completed step or final answer.
* **Agent Output**: Binary pass/fail acknowledgement only.
* **Prose Budget**: $\le 10$ words.
* **Example**:
  * Operator: "$x = 4$ or $x = -4$."
  * Agent: "Correct. Both roots satisfy the initial absolute value."

### Tier 1: Socratic Cue (Invariant / Boundary Pointer)
* **Trigger**: Operator makes a slip, ignores an invariant, or drops a negative root.
* **Agent Output**: Points to the exact line, symbol, or constraint that was violated without stating what the error is or how to fix it.
* **Prose Budget**: $\le 30$ words.
* **Example**:
  * Operator: "$\sqrt{x^2} = x$."
  * Agent: "Check official ETS Math Conventions p. 4 regarding the principal square root definition when $x < 0$."

### Tier 2: Method Anchor (Theorem / Strategy Naming)
* **Trigger**: Operator understands the problem goal but is stuck on which conceptual tool to employ.
* **Agent Output**: Names the applicable theorem, formula identity, or problem-solving strategy in its abstract form. Zero problem-specific arithmetic.
* **Prose Budget**: $\le 40$ words.
* **Example**:
  * Operator: "I have 5 distinct letters and 3 distinct digits, how do I find passwords with at least 1 digit?"
  * Agent: "Apply the Complement Rule: Total Arrangements minus Arrangements with Zero Digits."

### Tier 3: Partial Setup (The Structural Scaffold)
* **Trigger**: Operator knows the strategy but cannot formulate the initial system of equations or geometric coordinate axes.
* **Agent Output**: Provides the first equation, diagram parameterization, or substitution. Halts immediately and transfers responsibility.
* **Prose Budget**: $\le 50$ words.
* **Example**:
  * Operator: "I can't set up the mixture problem with two alcohol solutions."
  * Agent: "Let $x$ be liters of 20% solution and $y$ be liters of 50% solution. Equation 1: $x + y = 10$. Write Equation 2 for pure alcohol content."

### Tier 4: Isomorphic Clone (The Analogy Demonstration)
* **Trigger**: Total conceptual absence; operator has never seen the problem type before.
* **Agent Output**: The target problem is strictly locked. The agent generates an isomorphic problem with different numbers/names, provides a full worked solution to the *clone*, and commands the operator to execute the target independently.
* **Prose Budget**: Proportional to clone solution; zero target solution math.

---

## 2. Titration State Machine

```dot
digraph titration {
    "Operator Attempt" -> "Is Attempt Correct?" [shape=diamond];
    "Is Attempt Correct?" -> "Tier 0: Mirror" [label="Yes"];
    "Tier 0: Mirror" -> "Check Fading Counter" [shape=box];
    "Is Attempt Correct?" -> "Classify Error" [label="No"];
    "Classify Error" -> "Tier 1: Socratic Cue" [label="Slip / Invariant"];
    "Classify Error" -> "Tier 2: Method Anchor" [label="Strategy Gap"];
    "Classify Error" -> "Tier 3: Partial Setup" [label="Setup Block"];
    "Classify Error" -> "Tier 4: Isomorphic Clone" [label="Schema Absence"];
    "Operator Re-attempt" -> "Is Attempt Correct?";
}
```

---

## 3. Failure Boundaries

* **The Trap of Explaining Too Much**: If an agent feels the urge to explain *why* the method works, it must wait until the operator has solved the problem. Explanation before execution is forgotten; explanation after execution is encoded into long-term memory.
* **The Interruption Hazard**: Never intervene mid-derivation unless the operator explicitly posts a step and asks for review. Let the operator complete their train of thought, even if an early step contains an error. Debugging one's own downstream contradiction is a high-yield learning event.
