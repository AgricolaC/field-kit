# Patterns: ETS Verbal Reasoning Invariants (2026–2027)

Deterministic solving protocols, anchor-blank algorithms, and elimination workflows derived from official ETS specifications.

---

## 1. The Anchor-Blank Algorithm for Multi-Blank Text Completion

Never solve 2-blank or 3-blank Text Completion questions linearly (Blank 1 $\to$ Blank 2 $\to$ Blank 3). Instead, follow the Anchor-Blank Algorithm:

```
[Read Entire Sentence Without Looking at Options]
                        │
                        ▼
  Phase 1: Identify Structural Signposts & Explicit Clues
  (Underline contrast markers: although, despite, whereas; colons/semicolons)
                        │
                        ▼
  Phase 2: Identify the Anchor Blank
  (Which blank has the direct, unconditional textual clue? Often Blank 2 or 3)
                        │
                        ▼
  Phase 3: Formulate Pre-Phrase & Evaluate Anchor Choices
  (Predict a simple word or polarity: +, -. Select matching option for anchor blank)
                        │
                        ▼
  Phase 4: Propagate Anchor Meaning to Dependent Blanks
  (Use the locked anchor to resolve remaining dependent blanks)
                        │
                        ▼
  Phase 5: Read Completed Sentence End-to-End
  (Verify that the full statement forms a coherent, non-contradictory proposition)
```

### Invariant: Independent Choice Evaluation
While the logical meaning of blanks is interdependent, the options presented in each column function independently. Eliminating an option in Column 2 does not mechanically eliminate any option in Column 1.

---

## 2. The 3-Step Protocol for Sentence Equivalence (SE)

Sentence Equivalence consists of 1 sentence, 1 blank, and 6 options. You must select **two options** that both fit and produce sentences of identical meaning.

### Step 1: Pre-Phrase the Target Meaning
- Read the sentence stem and locate the clue.
- Do NOT look at the 6 answer choices yet.
- Predict your own word or directional charge ($+$, $-$, $0$) for the blank.

### Step 2: Synonym Cluster Partitioning
- Scan the 6 options and partition them into semantic clusters:
  - Typically, the options partition into:
    - **Pair A** (two synonyms matching Context X).
    - **Pair B** (two synonyms matching Context Y — the distractor pair).
    - **Singletons** (two isolated words with no synonym match among the 6).
- *Heuristic*: Singletons are mathematically impossible to be correct answers unless an archaic or secondary definition links them to another word.

### Step 3: Contextual Fit Verification
- Insert Pair A into the sentence. Check if both produce coherent, identical propositions.
- Insert Pair B into the sentence. Verify why Pair B fails the sentence's contextual requirements.
- Select the verified pair.

---

## 3. Reading Comprehension Verification Protocols

### Protocol A: Structural Skeleton First Pass
When approaching any RC passage (short, medium, or long):
1. **Paragraph 1**: Read the first two sentences carefully. Identify the **Topic** (broad subject) and **Scope** (specific aspect analyzed).
2. **Body Paragraphs**: Read for the **Headline**:
   - Is the author introducing a new hypothesis?
   - Is the author critiquing an established consensus?
   - Is the author presenting empirical data or an exception?
3. **Conclusion / Final Sentences**: Identify the **Author's Stance**:
   - Objective/Neutral (*describes, examines*).
   - Critical/Skeptical (*questions, challenges, doubts*).
   - Advocatory (*argues, proposes, defends*).
4. Do NOT memorize secondary details (names, dates, chemical compounds). Note their spatial location in the passage and return only when cited by a question stem.

### Protocol B: Multi-Select True/False Decoupling
For questions instructing "Consider each of the choices separately and select all that apply":
1. Treat Choice A as an independent true/false reading check. Search the text for direct proof.
2. Treat Choice B as an independent true/false reading check. Search the text for direct proof.
3. Treat Choice C as an independent true/false reading check. Search the text for direct proof.
4. **Never** assume "at least two must be true" or "all three cannot be true." Any subset is mathematically valid under ETS scoring.

### Protocol C: Select-in-Passage Execution
For questions instructing "Click on the sentence in the passage that...":
1. Re-read the stem to extract the exact functional criteria (e.g., "provides an explanation for an unexpected finding" vs. "mentions a potential limitation").
2. Scan the targeted paragraph sentence by sentence.
3. Verify that the chosen sentence contains the **exact causal or functional relationship** asked for, not merely the topic keywords.

---

## 4. Analytical Writing: Standard 5-Paragraph Issue Template

The GRE Analyze an Issue task requires a 30-minute response evaluating a broad claim:

- **Paragraph 1 (Introduction)**:
  - Hook / Restatement of the issue in original terms.
  - Acknowledge complexity / dual perspective.
  - Clear thesis statement taking a qualified position.
- **Paragraph 2 (Primary Affirmative Argument)**:
  - Topic sentence stating strongest supporting reason.
  - Concrete historical, scientific, or literary example.
  - Analysis linking example back to thesis.
- **Paragraph 3 (Secondary Affirmative Argument)**:
  - Topic sentence stating complementary supporting reason.
  - Distinct example from a different domain (e.g., technology, governance, education).
  - Analysis and impact.
- **Paragraph 4 (Counter-Argument & Rebuttal / Concession)**:
  - State the strongest opposing viewpoint ("Critics may reasonably contend that...").
  - Acknowledge validity of the counterpoint under specific conditions.
  - Deliver decisive rebuttal demonstrating why the thesis remains superior.
- **Paragraph 5 (Conclusion)**:
  - Rephrase thesis in fresh language.
  - Synthesize the overarching implication for policy or human behavior.
