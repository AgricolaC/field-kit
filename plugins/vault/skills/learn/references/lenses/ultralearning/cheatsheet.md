# Ultralearning Cheatsheet

Fast operational judgment rules, evaluation matrices, and diagnostic checklists derived from Scott Young's ultralearning methodology.

---

## Fast judgment rules

### Curriculum design
- **Benchmark first**: Never invent a curriculum from scratch. Locate 2 or 3 existing university syllabi, professional certification blueprints, or expert paths. Merge their overlapping core.
- **Prune before adding**: Remove extraneous elective topics. Keep only concepts, facts, and procedures required for your direct project milestone.
- **Enforce the 10% research cap**: When research reaches 10% of total planned sprint time, stop gathering resources and start day one of direct execution.

### Drill construction
- **Isolate the rate-limiting step**: Identify the specific sub-skill that caps your overall execution speed or error rate. If your drawing is inaccurate because perspective lines fail, do not draw full portraits; drill one-point and two-point perspective grids.
- **Slice components cleanly**: Separate the bottleneck from the overall activity. Isolate vocabulary recall from live conversational fluency, or algorithm mechanics from syntax debugging.
- **Time-box drill cycles**: Spend no more than 20% to 30% of total sprint hours in isolated drills. Return to direct practice regularly to verify whether the drill transfers to the real task.

### Retrieval practice
- **Closed-book default**: If you are testing comprehension, close the book and close the browser. If the notes are open, you are measuring visual recognition, not memory retention.
- **Free recall beats multiple choice**: Write down everything you remember from a chapter on a blank sheet of paper before looking at study questions or summaries.
- **Desirable difficulty over comfort**: Higher effort during retrieval produces deeper memory traces. Easy retrieval yields rapid forgetting.

---

## The 9 principles matrix

| Principle | Actionable rule | Primary failure mode | Detection heuristic |
|---|---|---|---|
| **1. Metalearning** | Spend 10% of total budget mapping Concepts, Facts, and Procedures before practice. | Sinking 50 hours into a poorly structured or obsolete learning path. | Buying 5 books without examining a syllabus or interviewing an expert. |
| **2. Focus** | Schedule 90-minute to 120-minute distraction-free blocks; track focus start times. | Fragmented multitasking and shallow attention switches. | Checking messages or switching browser tabs during problem solving. |
| **3. Directness** | Practice inside the authentic operational environment where the skill will be used. | The Proxy Trap: practicing in apps, flashcards, or tutorials that do not transfer. | High scores inside a gamified language app, inability to speak to a native speaker. |
| **4. Drill** | Find the bottleneck component; isolate it in focused micro-sessions; recombine. | Endless repetition of what is already comfortable while avoiding hard sub-skills. | Progress stalls despite consistent hours spent on whole-task practice. |
| **5. Retrieval** | Test recall immediately after exposure without consulting source material. | Passive review: highlighting, re-reading, and nodding along with lectures. | Feeling confident while reading, then freezing when asked to recreate the diagram from memory. |
| **6. Feedback** | Strip ego defensiveness; extract actionable corrections; ignore noisy praise or insult. | Dodging feedback to protect ego, or over-indexing on non-expert opinions. | Delaying public release or user testing because the project feels unready. |
| **7. Retention** | Use spaced repetition for facts; overlearn core procedures 50% past mastery. | The Leaky Bucket: rapid skill decay within 30 days after completing a sprint. | Complete amnesia regarding core commands or formulas two months after sprint completion. |
| **8. Intuition** | Deconstruct proofs and code mechanisms from first principles; use the Feynman Technique. | Memorizing recipes, steps, and boilerplates without understanding underlying causal laws. | Inability to adapt when a problem deviates slightly from standard textbook examples. |
| **9. Experimentation** | After acquiring core competence, explore non-standard tools, styles, and edge methods. | Copying mentors indefinitely; remaining a clone of standard introductory templates. | Plateauing at intermediate proficiency without developing an individual style or workflow. |

---

## The 10% research rule calculation

Allocate between 5% and 10% of your total projected learning sprint hours to metalearning research before beginning execution.

```
Total Sprint Hours (T) = Planned Weeks * Weekly Committed Hours
Research Budget (R)    = T * 0.10
```

### Standard sprint allocations

| Target scope | Total sprint hours (T) | Research allocation (R) | Direct execution hours |
|---|---|---|---|
| **Micro-sprint** (2 weeks @ 10h/wk) | 20 hours | 2 hours (10%) | 18 hours |
| **Quarterly sprint** (12 weeks @ 10h/wk) | 120 hours | 12 hours (10%) | 108 hours |
| **Full-time intensive** (3 months @ 40h/wk) | 480 hours | 24 to 48 hours (5% - 10%) | 432 to 456 hours |

### Research time breakdown
- **Curriculum and syllabus benchmarking (40%)**: Collect 3 representative syllabi, degree plans, or industry roadmaps. Compare shared prerequisites and textbooks.
- **Expert interviews (30%)**: Identify 2 individuals who mastered the skill within the last 5 years. Ask two questions: "What resources were essential?" and "What did you waste time on?"
- **Environment and tool setup (30%)**: Install compilers, buy foundational texts, configure IDEs, and set up raw work directories.

---

## Metalearning map template

Deconstruct any target skill into its three structural dimensions:

```markdown
# Metalearning Map: [Target Skill Name]
**Target Milestone**: [Concrete real-world deliverable or test]
**Total Planned Hours**: [Hours] | **Research Hours**: [10% Hours]

### 1. Concepts (Ideas to understand)
*What needs mental modeling, intuitive grasp, or causal reasoning?*
- [Concept 1]: [High-friction roadblock? Yes/No] -> [Anchor resource]
- [Concept 2]: [High-friction roadblock? Yes/No] -> [Anchor resource]
- [Concept 3]: [High-friction roadblock? Yes/No] -> [Anchor resource]

### 2. Facts (Information to memorize)
*What needs instant recall or brute-force memorization to prevent context switches?*
- [Fact Category 1]: [Count / Scope] -> [Spaced Repetition / Flashcard deck]
- [Fact Category 2]: [Count / Scope] -> [Spaced Repetition / Flashcard deck]

### 3. Procedures (Actions to practice)
*What requires physical coordination, muscle memory, or procedural execution?*
- [Procedure 1]: [Direct project task] -> [Isolated micro-drill]
- [Procedure 2]: [Direct project task] -> [Isolated micro-drill]

### Identified Bottleneck (The Rate-Limiting Step)
- Primary bottleneck: [The one sub-skill most likely to block progress]
- Isolation protocol: [Specific drill designed to remove the bottleneck]
```

---

## Directness audit checklist

Evaluate whether a planned learning activity constitutes direct practice or a deceptive proxy. If any item scores "No", redesign the task before proceeding.

- [ ] **1. Situational parity**: Does this activity take place inside the identical tool, medium, or context where the skill must be applied? (e.g. typing real code into an IDE vs selecting answers in a multiple-choice coding app).
- [ ] **2. Artifact parity**: Does this activity produce the authentic final artifact demanded by the real world? (e.g. writing a complete deployed web service vs following a guided step-by-step tutorial).
- [ ] **3. Constraint parity**: Are the constraints authentic? (e.g. speaking without pausing for a dictionary vs filling in blanks with unlimited time).
- [ ] **4. Cognitive driver parity**: Is the learner originating decisions, or merely reacting to structural cues provided by the teaching material?
- [ ] **5. Evaluation parity**: Is performance evaluated by real-world reality (compiler error, native speaker response, test harness pass/fail) rather than an artificial grading algorithm?

---

## Feedback classification and noise filtering

Not all feedback is equal. Filter incoming signals into three distinct tiers:

```
+-------------------------------------------------------------------+
| Tier 1: Corrective Feedback                                       |
| Signal: "You did X wrong; the correct mechanism is Y because Z."  |
| Source: Expert mentors, formal proofs, automated linters/tests.   |
| Action: High value. Incorporate directly into the next drill.     |
+-------------------------------------------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
| Tier 2: Informational Feedback                                    |
| Signal: "Your code threw an OutOfMemoryError at line 42."         |
| Source: Compilers, runtime environments, audience attention drops.|
| Action: High value. Points to the error, requires self-diagnosis. |
+-------------------------------------------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
| Tier 3: Outcome Feedback                                          |
| Signal: "Grade: B+", "Views: 1,420", "Pass/Fail".                 |
| Source: Exam scores, social media metrics, client approval.       |
| Action: Moderate value. Confirms whether threshold was met.       |
| Caution: Contains zero diagnostic information on how to improve.  |
+-------------------------------------------------------------------+
```

### Noise filtering rules
1. **Discard ego commentary**: Ignore general praise ("You are a genius") and vague criticism ("This is sloppy"). They do not change your next action.
2. **Prioritize frequency over polish**: Ten crude feedback cycles per day beat one comprehensive evaluation at the end of the month.
3. **Calibrate for the dip**: Expect early direct feedback to feel demoralizing. The discomfort confirms you have eliminated the protective cocoon of proxy exercises.
