# Cheatsheet: Make It Stick and Cognitive Learning Science

Fast judgment aids, schedule planners, trade-off matrices, and quantitative thresholds from Peter C. Brown, Henry L. Roediger III, and Mark A. McDaniel (2014).

---

## Fast judgment rules

1. **The Re-reading Invariant**: Re-reading text produces rapid fluency, not durable retention. If a review session consists of highlighting, skimming, or re-reading notes without self-testing, the session produces an illusion of mastery. Replace passive re-reading with active retrieval practice.
2. **Effortful Retrieval Rule**: Retrieval practice modifies memory. The more effortful the retrieval, the more storage strength is built. If recall feels effortless, the spacing interval is too short.
3. **Interleaving Rule**: Never practice one problem category to mastery in a single continuous block. Introduce variation before completing the block. Mastery during blocked practice is working memory execution, not long-term skill acquisition.
4. **Delayed Feedback Principle**: Withhold immediate answers during retrieval practice. Immediate feedback cuts short the cognitive search process. Delaying feedback until the attempt is complete forces the brain to search alternative associative pathways, improving subsequent error correction.
5. **Generation First Rule**: Attempt to solve a problem or explain a concept before being taught the solution. Even unsuccessful generation primes the mind to encode the structural features of the correct explanation when provided.
6. **Objective Calibration Standard**: Never assess mastery based on subjective confidence or familiarity. Use low-stakes, delayed objective tests with clear scoring criteria to calibrate self-assessment against reality.

---

## Intuitive versus empirical learning matrix

| Dimension | Intuitive practice (ineffective) | Empirical practice (durable) | Underlying cognitive mechanism |
|---|---|---|---|
| **Primary study method** | Highlighting, underlining, re-reading text and lecture slides. | Free recall, self-quizzing, brain dumps on blank paper, flashcards. | Testing effect: Retrieval reconstructs associative neural pathways; re-reading only exercises sensory recognition. |
| **Schedule distribution** | Massed practice: Cramming study into single long sessions before deadlines. | Spaced practice: Distributing study across expanding intervals over weeks or months. | Consolidation: Sleep and time allow synaptic consolidation to lock memories into durable cortical representations. |
| **Problem sequencing** | Blocked practice: Practicing all Type A problems, then all Type B, then Type C. | Interleaved practice: Scrambling problem classes (ABC, BCA, CAB). | Discriminative contrast: Learners practice diagnosing *which* method to select, not just executing a known formula. |
| **Context variation** | Fixed environment: Studying in the same quiet desk setting every session. | Varied practice: Changing environment, phrasing, problem context, and modalities. | Cue-dependent forgetting reduction: Encodes multiple distinct retrieval cues, enabling broad transfer to novel situations. |
| **Feedback timing** | Instant checking after every single step or question. | Delayed feedback provided after completing an entire retrieval set. | Reconsolidation: Cognitive struggle activates related mental models before corrective feedback reorganizes them. |
| **Problem introduction** | Reading textbook explanations and worked solutions before attempting problems. | Generative problem solving: Attempting solutions before receiving instruction. | Generation effect: Uninstructed problem attempts create cognitive need and activate relevant prior knowledge anchors. |
| **Self-assessment metric** | Fluency heuristic: "This feels easy and familiar, so I have mastered it." | Delayed objective retrieval accuracy on mixed tests. | Metacognitive calibration: Eliminates Dunning-Kruger bias and familiarity traps through objective performance data. |

---

## Interleaving schedule planner

Blocked practice groups problems by category: `AAA BBB CCC`. Interleaved practice scrambles categories: `ABC BCA CAB`.

```
BLOCKED SCHEDULE (Ineffective for long-term retention):
Session 1: [A1] [A2] [A3] [A4]  --> Algorithm A known in advance
Session 2: [B1] [B2] [B3] [B4]  --> Algorithm B known in advance
Session 3: [C1] [C2] [C3] [C4]  --> Algorithm C known in advance

INTERLEAVED SCHEDULE (Durable skill acquisition):
Session 1: [A1] [B1] [C1] [A2]  --> Learner must diagnose category for each item
Session 2: [B2] [C2] [A3] [B3]  --> Prevents rote mechanical execution
Session 3: [C3] [A4] [B4] [C4]  --> Trains discrimination of deep structural features
```

### The 4-step problem discrimination checklist
Blocked practice skips steps 1 and 2 entirely because the problem set title reveals the solution method. Interleaved practice forces all four steps on every item:

1. **Surface filter**: Discard incidental cover stories, variables, and problem phrasing.
2. **Structural identification**: Determine the underlying physical law, mathematical invariant, or algorithmic category.
3. **Strategy selection**: Retrieve the matching solution procedure from your catalog.
4. **Execution**: Calculate the solution and verify boundary conditions.

---

## Spaced repetition decay curves and optimal intervals

Robert and Elizabeth Bjork distinguish between two independent memory metrics:
- **Storage strength**: How deeply encoded and integrated a memory trace is within existing knowledge networks. Storage strength does not decay; it grows with retrieval and elaboration.
- **Retrieval strength**: How accessible the memory trace is at the current moment. Retrieval strength decays rapidly over time following Ebbinghaus forgetting dynamics.

The core invariant of spaced practice: **Retrieval practice builds maximum storage strength when retrieval strength is low**, which occurs when recall requires genuine mental effort after a period of delay.

```
Memory Accessibility (Retrieval Strength)
100% | \                                          /--- Spaced Test 3
     |  \           /--- Spaced Test 2           /
     |   \         /                            /
 50% |    \       /   Optimal Retrieval Window /
     |     \     /   (Target: 40% - 60% decay)/
     |      \   /                            /
  0% +-------\-/----------------------------/--------> Time (Days)
        Day 0  Day 1       Day 4          Day 14
```

### Optimal spacing interval schedule

| Stage | Timing | Target retrieval state | Operational goal |
|---|---|---|---|
| **Initial encoding** | Day 0 | Immediate post-session | Free recall summary on blank paper within 30 minutes of study. |
| **First spaced check** | Day 1 (24 hours) | Partial decay (30% to 50% forgotten) | Reconstruct core concepts without viewing source notes. Score and review errors. |
| **Second spaced check** | Day 4 (96 hours) | Noticeable retrieval effort required | Interleaved quiz mixing new material with Day 0 material. |
| **Third spaced check** | Day 14 (2 weeks) | Low retrieval strength | Varied application problems in novel formats. Deepens storage strength. |
| **Fourth spaced check** | Day 45 (6 weeks) | High storage, dormant retrieval | Comprehensive mixed assessment or real-world problem simulation. |

### Leitner box mechanics
- **Box 1 (Daily)**: New items and failed items.
- **Box 2 (Every 3 days)**: Items answered correctly once.
- **Box 3 (Every 7 days)**: Items answered correctly twice consecutively.
- **Box 4 (Every 14 days)**: Items answered correctly three times consecutively.
- **Box 5 (Every 30 days)**: Permanent maintenance items.
- **Demotion invariant**: Any retrieval failure in any box immediately resets the card to Box 1.

---

## Diagnostic checklist: Illusions of competence

Evaluate your learning workflow against these five cognitive distortion traps:

- [ ] **The Fluency Heuristic**: You read a paragraph, follow its logic smoothly, and conclude you know the material.
  - *Reality check*: Can you close the book and explain the mechanism to an empty room without checking the page?
- [ ] **The Familiarity Trap**: You look at a diagram or code snippet and recognize it immediately.
  - *Reality check*: Recognition is passive sensory matching. Can you draw the diagram or write the code from scratch on blank paper?
- [ ] **The Solution Peeking Trap (Hindsight Bias)**: You get stuck on a practice problem, peek at the answer key, think "I knew that," and mark it correct.
  - *Reality check*: If you peeked before writing the final step, you failed the retrieval. Mark it incorrect and reset the spacing interval.
- [ ] **The Lecture Clarity Illusion (Social Contagion)**: An instructor delivers a clear lecture with slides. You feel confident in your grasp.
  - *Reality check*: The instructor did the cognitive synthesis, not you. Test yourself 24 hours later without notes.
- [ ] **The Massed Mastery Mirage**: You complete 20 identical calculus problems in a row and get the last 15 right without errors.
  - *Reality check*: You did not learn calculus; you loaded a single algorithm into short-term working memory. Test yourself on three mixed problems next week.

---

## Quantitative thresholds and operational rules

- **80/20 Practice Ratio**: Dedicate at least 80% of total learning time to active retrieval, problem solving, and generation. Dedicate at most 20% to passive reading or listening.
- **Minimum 3 Interleaved Categories**: Never interleave fewer than 3 distinct problem classes. Two categories allow binary guessing without structural diagnosis.
- **24-Hour Initial Retrieval Window**: Conduct the first recall test within 24 hours of initial exposure. Forgetting is steepest in the first 24 hours.
- **50% Forgetting Threshold**: Schedule subsequent retrieval sessions when recall requires deliberate effort, but before the memory trace has completely vanished.
- **Zero-Peeking Rule**: Never inspect an answer key until an explicit prediction or solution is written down. Peeking eliminates the testing effect.
- **3 Consecutive Spaced Successes**: An item is considered durable only after three consecutive successful retrievals across expanding intervals.
