# Patterns and Protocols: Make It Stick and Cognitive Learning Science

Operational protocols, problem set designs, and calibration procedures from Peter C. Brown, Henry L. Roediger III, and Mark A. McDaniel (2014).

---

## Pattern 1: Effortful retrieval practice protocol

### Trigger
Processing study materials, textbook chapters, technical documentation, or system manuals where long-term retention and flexible recall are required.

### Mechanics and procedure
1. **Read one bounded section**: Complete a single pass through a chapter, article, or section. Do not use highlighters, underline text, or copy sentences into a notebook during reading.
2. **Close the source completely**: Put the book, document, or screen away. Do not look at notes or reference materials.
3. **Execute an active brain dump**: Take a blank sheet of paper or an empty text file. Spend 5 to 10 minutes writing down everything recalled from memory:
   - State core definitions and governing principles in your own words.
   - Sketch diagrams, flowcharts, or system interactions from memory.
   - Write equations and define each variable.
4. **Draft conceptual flashcards**: Formulate 3 to 5 targeted retrieval questions based on the recall attempt. Focus on mechanisms and causality ("Why does X cause Y?", "Under what conditions does algorithm Z fail?") rather than trivial terminology.
5. **Reopen source to audit errors**: Open the source text exclusively to verify your brain dump. Check for factual inaccuracies, subtle misconceptions, and omitted core concepts. Mark errors with red ink or explicit review tags.
6. **Schedule spaced repetitions**: Enter the questions into a spaced retrieval schedule (Day 1, Day 4, Day 14, Day 45). Always retrieve the answer before revealing the solution.

### Trade-offs
- **Benefits**: Strengthens neural storage strength, eliminates the fluency illusion, exposes knowledge deficits, and produces durable long-term retention.
- **Liabilities**: High cognitive effort; produces an initial subjective feeling of struggle and slow progress compared to the effortless comfort of re-reading.

### Failure modes
- **Peeking during recall**: Checking notes before finishing the written recall attempt, which degrades retrieval into passive recognition.
- **Surface trivia flashcards**: Writing flashcards that test isolated vocabulary words instead of causal mechanisms and structural relationships.
- **Skipping error verification**: Omitting the post-recall source audit, which risks reinforcing uncorrected misconceptions.

---

## Pattern 2: Interleaved problem set generator

### Trigger
Designing practice sessions for mathematics, programming, systems design, or diagnostics where learners must select and apply multiple distinct algorithms or formulas.

### Mechanics and procedure
1. **Select at least three distinct problem classes**: Choose 3 to 5 problem categories that share surface similarities but require different underlying solution methods (for example, in mechanics: conservation of momentum, conservation of energy, and Newton's laws).
2. **Assemble a problem pool**: Collect 4 to 6 representative problems for each class.
3. **Strip all contextual labels**: Remove chapter references, section numbers, formula sheet pointers, and topic titles from every problem. Ensure each problem stands as an unannotated prompt.
4. **Scramble the sequence**: Randomize or rotate the problem order so that no two problems of the same class occur sequentially (for example: A1, B1, C1, A2, C2, B2).
5. **Enforce a classification step**: Require the solver to complete an explicit classification prompt before doing any calculations:
   - "Which category does this problem belong to?"
   - "What structural invariant or feature dictates this choice?"
   - "Which algorithm or formula will you apply?"
6. **Evaluate classification and execution separately**: Score whether the correct method was chosen independently from whether mathematical calculation steps were accurate.

### Trade-offs
- **Benefits**: Trains structural discrimination, teaches learners to diagnose *which* tool to use in unannounced real-world scenarios, and resists superficial problem framing.
- **Liabilities**: Increases error rates during practice; slows down problem completion times; feels chaotic and frustrating to learners accustomed to blocked sets.

### Failure modes
- **Mini-blocking**: Sequencing problems as AABBCC, which allows short-term working memory to carry over between problems and bypasses diagnosis.
- **Binary sets**: Interleaving only 2 categories, allowing learners to guess by simple elimination rather than structural reasoning.
- **Leaking surface cues**: Leaving clues in problem typography, variable naming conventions, or ordering that hint at the underlying class.

---

## Pattern 3: Generative problem solving protocol

### Trigger
Introducing a new concept, mathematical technique, system architecture, or diagnostic method before delivering a lecture or reading an instructional text.

### Mechanics and procedure
1. **Define the problem challenge**: Formulate a concrete, difficult problem requiring the target concept to solve. Present the inputs, outputs, environmental constraints, and objective clearly.
2. **Withhold the canonical solution**: Provide no formulas, algorithms, or worked examples.
3. **Mandate an unassisted solution attempt**: Spend 15 to 20 minutes attempting to solve the problem independently on paper:
   - Draft candidate models and hypotheses.
   - Sketch diagrams and trace test cases.
   - Apply existing tools and observe where they break down.
4. **Log the point of failure**: If unable to solve the problem, write down the exact barrier: "My existing approach fails here because I have no mechanism to handle constraint X without increasing complexity."
5. **Deliver direct instruction**: Study the textbook explanation, lecture, or reference implementation immediately following the generative struggle.
6. **Perform comparative reflection**: Compare your generated attempt against the canonical solution. Identify which assumptions differed, what hidden invariant the canonical solution exploited, and why your intuitive approach failed.

### Trade-offs
- **Benefits**: Primes the brain to notice structural subtleties in the solution; creates a cognitive need that anchors new concepts; enhances retention and transfer.
- **Liabilities**: Requires high tolerance for initial failure; consumes 20 minutes of instructional time before formal content delivery begins.

### Failure modes
- **Premature surrender**: Giving up after 60 seconds without authentic cognitive effort, failing to activate existing mental models.
- **Unproductive thrashing**: Forcing a learner to struggle for hours without the foundational prerequisites, leading to demoralization rather than productive priming.
- **Omitting the comparative reflection**: Receiving the correct answer without analyzing why the generative attempt fell short.

---

## Pattern 4: Metacognitive calibration audit

### Trigger
Evaluating readiness before an exam, operational deployment, incident response shift, or architectural review where subjective confidence must match empirical competence.

### Mechanics and procedure
1. **Assemble an objective test battery**: Build a set of 10 to 15 realistic assessment tasks covering the full scope of the domain under test conditions (no reference aids, strict time limits).
2. **Log prospective confidence ratings**: Before answering each question, write down an explicit percentage (0% to 100%) indicating confidence that your answer will be completely correct.
3. **Complete the assessment unassisted**: Execute the tasks under strict test conditions. Commit to explicit, unambiguous written answers.
4. **Score with an external objective key**: Grade the assessment using a strict rubric, automated test runner, or external peer reviewer. Give zero credit for partial guesses or post-hoc justifications.
5. **Compute the calibration delta**: For each question and for the overall set, calculate:
   $$\text{Calibration Gap} = \text{Mean Confidence (\%)} - \text{Actual Accuracy (\%)}$$
6. **Classify discrepancies into action buckets**:
   - **Overconfidence gap** (High confidence, wrong answer): Identify the misleading fluency cue or familiarity trap. Flag the topic for immediate unlearning and generative re-testing.
   - **Underconfidence gap** (Low confidence, correct answer): Material is learned but lacks retrieval speed. Assign low-stakes timed retrieval drills to build fluency.
   - **Accurately calibrated** (Confidence matches outcome): Maintain on standard spaced interval schedule.

### Trade-offs
- **Benefits**: Eliminates the Dunning-Kruger effect, exposes dangerous blind spots before high-stakes failures, and trains accurate self-monitoring.
- **Liabilities**: Uncomfortable confrontation with personal ignorance; requires disciplined creation of rigorous, unbiased testing instruments.

### Failure modes
- **Soft grading**: Awarding partial credit on vague answers by rationalizing "I knew what I meant," which preserves the illusion of competence.
- **Post-hoc confidence estimation**: Rating confidence after seeing the question and writing the answer, which allows hindsight bias to inflate confidence scores.
- **Ignoring the overconfidence bucket**: Treating wrong answers with high confidence as simple typos or careless mistakes rather than fundamental conceptual errors.
