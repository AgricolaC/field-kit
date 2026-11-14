# Cheatsheet: ETS Verbal Reasoning Invariants (2026–2027)

Deterministic decision matrices, pacing benchmarks, and trap elimination rules for GRE Verbal Reasoning.

---

## 1. 2026–2027 Test Administration & Pacing Benchmarks

The Shorter GRE Verbal Measure consists of **27 total questions** across two computer-adaptive sections:

| Section | Questions | Allotted Time | Target Pacing Per Question | Strategy Buffer |
|---|---|---|---|---|
| **Verbal Section 1** | 12 questions | 18 minutes | ~1.50 min (90 sec) | 1.5 min review buffer |
| **Verbal Section 2** | 15 questions | 23 minutes | ~1.53 min (92 sec) | 2.0 min review buffer |
| **Total Verbal** | 27 questions | 41 minutes | — | Adaptive to Section 1 |

### Target Time Allocation by Question Type:
- **Text Completion (1 Blank)**: 30–45 seconds.
- **Text Completion (2 Blanks)**: 60–75 seconds.
- **Text Completion (3 Blanks)**: 90–105 seconds.
- **Sentence Equivalence**: 45–60 seconds.
- **Reading Comprehension (Short passage, 1–2 Qs)**: 2.5–3 minutes total.
- **Reading Comprehension (Medium passage, 3–4 Qs)**: 4.5–6 minutes total.

---

## 2. Zero-Partial-Credit Invariant Table

| Question Type | Format | Selection Requirement | Scoring Rule | Failure Mode |
|---|---|---|---|---|
| **Text Completion (1 Blank)** | 1 blank, 5 choices | Pick exactly 1 choice | 1 pt if correct, 0 if wrong | Picking near-synonym |
| **Text Completion (2 Blanks)** | 2 blanks, 3 choices each | Pick 1 choice per blank (both required) | **Zero partial credit** (1 correct = 0 pts) | Solving linearly; guessing blank 1 |
| **Text Completion (3 Blanks)** | 3 blanks, 3 choices each | Pick 1 choice per blank (all 3 required) | **Zero partial credit** (2 correct = 0 pts) | Falling for internal contradiction |
| **Sentence Equivalence** | 1 blank, 6 choices | Pick exactly 2 choices | **Zero partial credit** (1 correct = 0 pts) | Picking unrelated synonym pair |
| **RC Single-Choice** | 5 choices | Pick exactly 1 choice | 1 pt if correct, 0 if wrong | Extrapolating beyond text |
| **RC Multi-Select** | 3 choices (A, B, C) | Pick 1, 2, or all 3 choices | **Zero partial credit** (missing 1 = 0 pts) | Treating options as mutually dependent |
| **RC Select-in-Passage** | Full passage text | Click 1 exact sentence | 1 pt if correct, 0 if wrong | Clicking adjacent context sentence |

---

## 3. Structural Indicator Signpost Matrix

Text Completion sentences rely on structural signposts rather than intuition:

| Indicator Category | Structural Signposts | Logical Impact on Blank |
|---|---|---|
| **Direct Contrast** | *although, however, despite, nevertheless, yet, but, whereas, while, conversely, in contrast* | **Inverts polarity** of target blank relative to clue |
| **Indirect / Subtle Contrast** | *ironically, surprisingly, unexpectedly, belie, paradoxical, far from, anything but* | **Negates expectations**; requires opposite semantic value |
| **Continuation / Support** | *moreover, furthermore, also, in addition, likewise, similarly, indeed* | **Preserves polarity**; reinforces preceding sentiment |
| **Cause & Effect** | *because, consequently, therefore, thus, since, hence, so... that, leads to* | Blank must directly explain or cause the consequence |
| **Definitional Restatement** | *that is, in other words, colon (:), semicolon (;), dash (—), namely* | Clause after punctuation **restates or defines** the clue |

---

## 4. The 4 ETS Verbal Distractor Traps

1. **The Isolated Synonym Pair Trap (SE)**:
   Two answer choices are exact dictionary synonyms of each other, but when inserted into the sentence, they make no logical sense or contradict the passage context.
   *Defense*: Do not pick choices based on pairing alone. Verify contextual fit first.
2. **The Real-World Fact Trap (RC)**:
   An answer choice is scientifically, historically, or factually true in reality, but is **never stated or supported by the author in the passage**.
   *Defense*: Treat the passage as a closed world. If it is not in the text, it is false.
3. **The Extreme Qualifier Trap (RC / TC)**:
   Choices using unconditional absolutes: *always, never, solely, entirely, impossible, only*.
   *Defense*: Eliminate unless the passage text explicitly uses identical extreme language. Moderate passages demand moderate answer choices (*often, may, tends to, partially*).
4. **The Half-Right Multi-Select Trap (RC)**:
   In 3-choice multi-select questions, evaluating choices comparatively rather than as three isolated True/False propositions.
   *Defense*: Evaluate Choice A independently. Evaluate Choice B independently. Evaluate Choice C independently. Any subset $\{A\}, \{B\}, \{C\}, \{A,B\}, \{A,C\}, \{B,C\}, \{A,B,C\}$ is equally valid.
