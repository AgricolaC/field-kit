# Context Economics & Information Hierarchy

Principles governing attention allocation, context budgets, progressive disclosure, and router mechanics for agent documents.

---

## 1. The Two Loads

Every document and instruction added to an agent system spends one of two budgets:

1. **Context Load**: The cost of always-loaded material on the agent's context window (system prompts, `AGENTS.md`, and routed skill descriptions). Every token in this budget is paid on *every turn*, competing directly with task reasoning.
2. **Cognitive Load**: The cost on the human operator or router to remember that a capability exists and choose when to invoke it. This is the index cost. Explicit-only skills (`disable-model-invocation: true`) trade context load for cognitive load.

**Rule of thumb:** Reserve context load exclusively for instructions that must fire autonomously across diverse sessions. Shift everything else behind explicit names, progressive disclosure pointers, or router skills.

---

## 2. Context Pointers

A **context pointer** is a reference in context that points to out-of-context material and specifies the condition for reading it. A skill description is a context pointer to `SKILL.md`; a link in `SKILL.md` is a context pointer to a reference file.

- **Front-load the leading word:** Place the primary trigger noun or verb at the very front of the pointer.
- **One trigger per branch:** Do not pad descriptions with synonyms. Identify genuinely distinct use cases and assign each a single trigger phrase.
- **Prune identity:** Do not state what the body already explains. State *what* and *when*, never *how*.

---

## 3. Information Hierarchy Ladder

Rank every piece of guidance on a three-tier ladder according to how immediately the agent needs it:

1. **In-File Step (Primary Tier):** The linear, ordered actions the agent must perform. Must remain concise and visible.
2. **In-File Reference (Secondary Tier):** Definitions, invariants, and checklists consulted across multiple steps in the main workflow.
3. **Disclosed Reference (Tertiary Tier):** Specialized edge-case playbooks, vendor-specific syntax, diagnostic deep-dives, or historical context moved to sibling files in `references/` or `playbooks/`.

### Progressive Disclosure
- Move material down the ladder whenever it applies only to a subset of execution branches.
- Inline what every branch needs; disclose what only some branches reach.
- Keep references **one level deep**: Link directly from `SKILL.md` to reference files. Avoid deep reference chains (`SKILL.md` → `a.md` → `b.md` → `c.md`).

---

## 4. Invocation Economics

### Model-Invoked (Routed)
- Omit `disable-model-invocation: true`.
- Requires an active `description` that is injected into startup context.
- Competes for attention in every session.
- Must satisfy strict routing criteria (e.g. minimum 6 context words in router tables, distinct trigger triggers).

### User-Invoked (Explicit-Only / Deferred)
- Include `disable-model-invocation: true`.
- Description is excluded from the system prompt listing; incurs zero context cost.
- Invoked explicitly by the user or named directly by a router skill.
- Must be reachable from a primary router or `AGENTS.md` to prevent being orphaned.

---

## 5. Router Skills

When explicit-only skills multiply beyond what an operator can comfortably remember, introduce a **Router Skill** (such as `core:flow` for task shapes, or `meta:writing-skills` for the 6 Source Modalities):
- A router skill acts as an authoritative index and clearinghouse.
- It maps ambiguous inbound work shapes to settled execution playbooks.
- It provides structured criteria and decision trees without loading the underlying playbooks until the route is chosen.
- In `meta:writing-skills`, routing across the 6 Source Modalities (Intent, Literature, Codebase, Specs, Traces, Merge) protects the startup budget by keeping detailed ingestion playbooks in `references/` while exposing a $\le 150$-line router table.

---

## 6. Language Levers: Leading Words & No-Ops

- **Leading Words:** Anchor instructions on established domain terms or model pretraining concepts (*tight*, *red*, *seam*, *depth*) rather than inventing novel prose. A single strong leading word carries more semantic weight than a paragraph of explanation.
- **Prompt the Positive:** Avoid steering purely through prohibitions ("Don't do X"). Negations keep the forbidden concept active in context. State the positive contract clearly.
- **Ruthlessly Prune No-Ops:** If the model already exhibits the desired behavior by default, remove the instruction. A rule that doesn't alter behavior spends context tokens for zero return.
