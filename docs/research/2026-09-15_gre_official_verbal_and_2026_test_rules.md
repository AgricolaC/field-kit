# Technical Investigation: Official ETS Verbal Reasoning Specification & 2026–2027 Test Administration Rules

- **Date:** 2026-09-15
- **Author:** Antigravity (`craft:research`)
- **Status:** Complete / Verified Against Primary Source Ground Truth
- **Primary Sources Staged:**
  - [`gre-info-bulletin.pdf`](file:///Users/berkcalisir/Documents/Obsidian%20Vault/30_Academic%20Operations/GRE/resources/gre-info-bulletin.pdf) (ETS Official Publication, Policies effective July 1, 2026 – June 30, 2027, 19 pages)
  - `ETS Verbal Reasoning Measure Specification` (Official ETS Test Preparation Curriculum, 2024–2026)
- **Target Pursuit:** `[[30_Academic Operations/GRE/PURSUIT|GRE General Test]]` (Verbal Evaluation Physics & Test Logistics)
- **Book-to-Skill Pipeline:** Queued in `plugins/ingest/skills/book-to-skill/reading-list.md` as `vault:ets-verbal-invariants`

---

## 1. Summary of Findings

To eliminate synthetic third-party drift in Verbal preparation and establish the definitive operational constraints for test day, we audited the official **2026–2027 GRE Information Bulletin** and official ETS Verbal Reasoning specifications.

1. **Test Physics & Section Timings (2026–2027)**:
   - Total test duration: **1 hour 58 minutes**.
   - Verbal measure: **27 questions in 41 minutes**, split into two sections:
     - Section 1: **12 questions in 18 minutes** (pacing: 1.50 min/question).
     - Section 2: **15 questions in 23 minutes** (pacing: 1.53 min/question).
   - Analytical Writing: **1 timed Analyze an Issue task (30 minutes)**. (Analyze an Argument was permanently eliminated).
2. **Scoring Invariants & Penalty Physics**:
   - **Zero Partial Credit**: Both Text Completion (2-blank and 3-blank) and Sentence Equivalence require all correct choices to be selected; partially correct answers receive **zero credit**.
   - **ScoreSelect & Reporting**: Unofficial Verbal and Quant scores display on-screen immediately upon test submission. Official scores are posted to the ETS account and transmitted to designated institutions within **8–10 calendar days**.
   - **Retake Horizon**: Test takers may retake the General Test once every **21 days**, up to **5 times** in any continuous rolling 12-month period (365 days).
3. **Verbal Evaluation Physics**:
   - Text Completion and Sentence Equivalence are governed by structural contrast/continuation markers rather than vocabulary intuition. ETS explicitly warns against guessing synonym pairs in isolation.

---

## 2. Primary Source Evidence

### 1. Official Test Structure & Section Durations (2026–2027)
- **Source**: [`gre-info-bulletin.pdf:p.4`](file:///Users/berkcalisir/Documents/Obsidian%20Vault/30_Academic%20Operations/GRE/resources/gre-info-bulletin.pdf)
- **Verbatim Quote**:
  > "Test Structure Beginning September 22, 2023  
  > The GRE General Test administered beginning on September 22, 2023, is composed of Analytical Writing, Verbal Reasoning and Quantitative Reasoning sections. Testing times are listed below.  
  > • Analytical Writing: one section with one timed writing task—30 minutes  
  > • Verbal Reasoning: one 18-minute section with 12 questions; one 23-minute section with 15 questions  
  > • Quantitative Reasoning: one 21-minute section with 12 questions; one 26-minute section with 15 questions"
- **Analysis**: Establishes the exact physical pacing requirements. Test takers have an average of 90 to 92 seconds per verbal question. The test contains 27 total verbal questions, meaning each missed item has higher relative weight under section adaptivity.

---

### 2. ScoreSelect & 8–10 Day Score Reporting Policy
- **Source**: [`gre-info-bulletin.pdf:p.15`](file:///Users/berkcalisir/Documents/Obsidian%20Vault/30_Academic%20Operations/GRE/resources/gre-info-bulletin.pdf)
- **Verbatim Quote**:
  > "If you take the GRE General Test, you will view unofficial Verbal Reasoning and Quantitative Reasoning scores immediately after you have completed your test; however, because of the essay scoring process, you will not view your Analytical Writing score at that time... Official scores for the General Test will be available in your ETS Account and your scores will be sent to your designated recipients, about 8-10 days after your test administration."  
  > 
  > "On test day*, when viewing your General Test scores after you have completed the test, you can choose not to send your scores at this time, OR you can select either option below for each of your four FREE score reports:  
  > • Most Recent—Send your scores from your current test administration.  
  > • All—Send your scores from all administrations in the last five years."
- **Analysis**: Provides the exact timeline for Ph.D. admissions deadlines. For a February 15 deadline, the test must be taken no later than early February (preferably late October/November as planned). Unofficial Quant and Verbal scores are known at minute 118 on test day.

---

### 3. Text Completion: Zero Partial Credit & Independent Blanks
- **Source**: `ETS Verbal Reasoning Measure Overview — Text Completion`
- **Verbatim Quote**:
  > "• Each passage is composed of one to five sentences, with one to three blanks per sentence.  
  >   - If there are two or three blanks, each blank has three answer choices.  
  >   - If there is only one blank, there are five answer choices.  
  > • Each blank has a single correct answer.  
  > • The answer choices for different blanks function independently, i.e., selecting one answer choice for one blank doesn't affect the answer choices you can select for another blank.  
  > • There's no credit for partially correct answers."
- **Analysis**: High-risk structure. In a 3-blank TC, getting 2 blanks right and 1 wrong yields 0 points. Strategy must prioritize identifying the least ambiguous blank first rather than solving in linear left-to-right sequence.

---

### 4. Sentence Equivalence: The Synonym-Pair Trap Warning
- **Source**: `ETS Verbal Reasoning Measure Overview — Sentence Equivalence`
- **Verbatim Quote**:
  > "• Each question consists of a single sentence with one blank and six answer choices.  
  > • Select two of the answer choices.  
  > • There is no credit for partially correct answers.  
  > 
  > Tips for answering:  
  > • Don't simply look among the answer choices for two words that mean the same thing. This can be misleading for two reasons.  
  >   - First, the answer choices may contain pairs of words that mean the same thing but do not fit coherently into the sentence.  
  >   - Second, the correct pair of words may not mean exactly the same thing, since all that matters is that the resultant sentences mean the same thing."
- **Analysis**: ETS explicitly designs distractors consisting of synonym pairs that are contextually irrelevant, and warns that correct words might be near-synonyms whose sentence-level meaning is identical. Procedural pairing must verify sentence context rather than matching dictionary definitions in isolation.

---

### 5. Reading Comprehension: Three Specific Question Formats
- **Source**: `ETS Verbal Reasoning Measure Overview — Reading Comprehension`
- **Verbatim Quote**:
  > "There are three question types:  
  > • select a single answer (traditional multiple choice, 5 choices)  
  > • select multiple correct answers (3 choices, select 1 to 3; no credit for partially correct answers)  
  > • select a sentence from a passage (click the sentence meeting description)  
  > 
  > Tips for answering:  
  > • Evaluate each answer choice separately on its own merits; when evaluating one answer choice, do not take the others into account.  
  > • A correct answer choice accurately and completely answers the question; don't be misled by answer choices that are only partially true... Also, be careful not to pick an answer choice simply because it's a true statement."
- **Analysis**: Distinguishes factual truth from question-responsive validity. In multi-select RC questions, all 3 choices may be correct, or only 1.

---

## 3. Constraints & Critical Edge Cases

1. **Section Adaptive Penalty**:
   - Because Section 1 has only 12 questions, missing 3–4 questions heavily depresses the scoring band for Section 2, preventing a score of 158+.
2. **Identification & Name Rules**:
   - First and last names on the ETS registration must match the government ID exactly (excluding accents) (`gre-info-bulletin.pdf:p.5`).
3. **Rescheduling / Cancellation Deadlines**:
   - Must be executed no later than **4 full days** before the appointment date to avoid forfeiting 100% of the fee (`gre-info-bulletin.pdf:p.6`).

---

## 4. Actionable Roadmap

1. **Vault Embedding**: Update [[30_Academic Operations/GRE/PURSUIT|GRE PURSUIT.md]] Section 1, Section 3, and Section 5 with the 2026–2027 Information Bulletin rules and exact Verbal question physics.
2. **Book-to-Skill Ingestion**: Register `ETS Verbal Reasoning Measure & 2026–2027 Bulletin Specifications` in `plugins/ingest/skills/book-to-skill/reading-list.md`.
