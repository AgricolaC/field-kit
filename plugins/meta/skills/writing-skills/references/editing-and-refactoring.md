# Editing & Refactoring Skills

Operational protocol for refining, compressing, deepening, and maintaining existing agent skills without introducing regression or instruction bloat.

---

## 1. Trigger & Scope

Use when:
- A skill is bloated, exceeding the $\le 150$ lines ceiling on root `SKILL.md`.
- A skill contains outdated patterns, broken links, or redundant prose.
- A skill triggers incorrectly, hallucinates tool parameters, or fails to enforce a necessary invariant.

---

## 2. The Iron Law of Editing

```
NO SKILL EDIT WITHOUT A FAILING TEST FIRST
```

If you edit a skill without a baseline test proving the existing version fails, revert the edit. Do not keep untested modifications.

1. **Test Existing Behavior:** Run the target scenario with the current skill version. Document what fails or where ambiguity occurs.
2. **Apply Minimal Delta:** Change only the instructions necessary to fix the documented failure.
3. **Verify Zero Regression:** Re-run the baseline test and surrounding test battery to prove no unintended behavior shifts.

---

## 3. Compression & Unslop Techniques

### 1. Cut Conversational Boilerplate & AI Tells
Remove:
- Meta-commentary (*"In this section, we will explore..."*).
- Sycophantic adjectives (*"delightful"*, *"robust"*, *"world-class"*, *"seamless"*).
- Passive throat-clearing (*"It is important to remember that..."* $\to$ state the rule directly).
- Rhetorical questions (*"Why does this matter?"*).

### 2. Convert Prose Lectures into Structural Shapes
- **Bad:** A 15-line paragraph explaining how to structure JSON outputs and cautioning against omitting keys.
- **Good:** A 6-line TypeScript interface or JSON schema block showing the exact required structure.

### 3. Replace Nuance Clauses with Observable Predicates
- **Bad:** *"Avoid doing X unless you feel the context justifies it."* (Opens infinite model negotiation).
- **Good:** *"Do not do X if `flag == false`. When `flag == true`, invoke Y."*

### 4. Zero Excuse Tables
Never include tables debating imaginary user or model excuses (*"I was tired"*, *"It's too simple to test"*). These tables prime models on failure patterns and waste tokens. State the rule and the non-negotiable negative boundary.

---

## 4. Deepening: Migrating to Topology C

When a skill expands past 150 lines:
1. **Preserve Root as Router:** Retain the decision tree, the primary operational flow, and core invariants in `SKILL.md`.
2. **Extract Decision Rules to `cheatsheet.md`:** 1-page lookup tables, flag combinations, and quick judgment matrices.
3. **Extract Recipes to `patterns.md`:** Detailed multi-file code examples, end-to-end boilerplate, and implementation snippets.
4. **Extract Vocabulary to `glossary.md`:** Canonical terms, formulas, and anti-synonyms.
5. **Extract Theory to `references/`:** Long-form explanations, background papers, and architecture design rationale.

---

## 5. Script Extraction

Whenever a skill explains a complex, multi-step bash command or formatting routine in prose:
1. Extract the bash pipeline into an executable script under `scripts/` or `bin/`.
2. Add a unit test or validation check.
3. Replace the 30 lines of markdown instructions with a 1-line script invocation command.
