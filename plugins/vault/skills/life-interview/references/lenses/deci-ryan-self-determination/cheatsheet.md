# Cheatsheet: self-determination theory and incentive design

Operational judgment rules, the 6-stage organismic integration continuum, basic psychological needs diagnostic rubric, feedback triage matrix, and toxic gamification triggers from Ryan & Deci (2017).

## Fast judgment rules

- **When designing incentives for an interesting task**, never attach performance-contingent cash, badges, or tangible rewards, because contingent payoffs shift the perceived locus of causality outward and permanently crowd out intrinsic interest.
- **When a task is tedious but mandatory**, provide a verifiable rationale and acknowledge the friction, because people internalize value into identified regulation only when they understand the purpose without feeling manipulated.
- **When introducing performance telemetry**, make metrics pull-based and private to the user rather than broadcast to managers, because visible surveillance converts helpful diagnostics into coercive controlling pressure.
- **When tracking habits**, eliminate consecutive-day streaks and reset penalties, because streak loss triggers introjected shame and rapid collapse into amotivation.
- **When an actor procrastinates repeatedly**, audit for introjected regulation rather than lack of willpower, because self-coercive "shoulds" produce internal friction and rapid ego depletion.
- **When measuring an incentive program**, evaluate persistence after rewards are discontinued, because high activity during reward distribution reflects external regulation rather than true internalization.
- **When delivering evaluative feedback**, describe technical facts and effectance data rather than person-level traits or compliance standards, because praising intelligence creates defensive fragility and praising compliance undermines autonomy.
- **When an actor exhibits exhaustion**, offer low-stakes autonomy and competence restoration rather than passive isolation, because volitional engagement in self-directed tasks replenishes subjective vitality faster than idle recovery.

## The 6-stage organismic integration continuum

The Organismic Integration Theory (OIT) taxonomy orders motivation by degree of autonomy, from complete non-regulation to pure intrinsic drive.

| Stage | Type | Perceived locus of causality (PLOC) | Regulatory processes | Emotional correlates | Persistence quality | Architectural remedy |
|---|---|---|---|---|---|---|
| **Amotivation** | Non-regulation | Impersonal | Non-intentional, non-valuing, incompetence belief | Apathy, futility, helplessness, depression | Zero persistence; abandonment at first obstacle | Rebuild competence with micro-tasks; establish safety and connection |
| **External regulation** | Extrinsic | External | Salience of external payoffs, punishments, compliance mandates | Resentment, anxiety, transactional calculation | Ephemeral; ceases immediately when contingencies or surveillance stop | Remove penalties; offer rationale and choice over methods |
| **Introjected regulation** | Extrinsic | Somewhat external | Ego-involvement, internal guilt, shame avoidance, contingent self-esteem | Guilt, chronic anxiety, defensive pride, imposter dread | Fragile and volatile; high burnout rate despite bursts of frantic effort | Decouple self-worth from performance; eliminate moralized language |
| **Identified regulation** | Extrinsic | Somewhat internal | Conscious valuing of activity, personal endorsement of goals | Commitment, focus, purposeful acceptance | Stable and resilient; persists through friction because the outcome matters | Connect task mechanics to the user's explicit personal objectives |
| **Integrated regulation** | Extrinsic | Internal | Congruence, synthesis of identification with core self and values | Harmony, alignment, settled self-direction | High persistence and durability; activity aligns with total life structure | Remove bureaucratic friction; grant end-to-end task ownership |
| **Intrinsic motivation** | Intrinsic | Internal | Inherent interest, curiosity, spontaneous enjoyment, flow | Joy, vitality, deep absorption, playful excitement | Highest persistence and creativity; self-sustaining without external prompts | Protect from external metrics, quotas, and contingent evaluation |

## The 3 basic psychological needs diagnostic rubric

Ryan & Deci demonstrate that psychological wellness and autonomous motivation depend on satisfying three innate nutriments.

### 1. Autonomy
The experience of volition, agency, and wholehearted self-endorsement of one's actions. Opposite of heteronomy (feeling pushed by external or internal forces).

- **Satisfaction indicators**: Actor initiates tasks voluntarily, experiments with alternative approaches, speaks with authentic ownership ("I chose to", "I decided"), and accepts responsibility for errors.
- **Thwarting indicators**: Actor displays malicious compliance, waits passively for orders, expresses chronic resentment ("I have to", "They make me"), or rebels destructively.
- **Environmental supports**: Meaningful rationale for constraints, wide latitude in method selection, open-ended problem statements, and voluntary scheduling.
- **Environmental thwarts**: Micromanagement, surveillance software, mandatory scripts, punitive deadlines, and language containing "must", "should", or "required".
- **Diagnostic query**: "Does the actor feel they are the author of their daily actions, or do they feel like a pawn in someone else's system?"

### 2. Competence
The experience of effectance, mastery, and capacity to operate on and master environmental challenges.

- **Satisfaction indicators**: Actor seeks out calibrated challenges, demonstrates curiosity, absorbs failure as informational signal, and tracks personal skill progression.
- **Thwarting indicators**: Actor avoids unfamiliar tasks, hides errors, experiences chronic dread of exposure, or settles into learned helplessness.
- **Environmental supports**: Calibrated difficulty matching current skill, immediate diagnostic feedback, progressive disclosure of complexity, and error tolerance.
- **Environmental thwarts**: Unclear success criteria, sudden difficulty spikes, public humiliation for errors, and lack of effectance telemetry.
- **Diagnostic query**: "Does the environment provide clear feedback that allows the actor to feel increasingly effective over time?"

### 3. Relatedness
The experience of mutual care, belonging, and authentic connection with peers and community.

- **Satisfaction indicators**: Actor shares unvarnished feedback, offers unprompted assistance to peers, expresses psychological safety, and collaborates without defensiveness.
- **Thwarting indicators**: Actor isolates defensively, withholds knowledge, treats peers as competitive threats, and exhibits transactional cynicism.
- **Environmental supports**: Cooperative group goals, mutual vulnerability, shared mission context, and unconditional personal respect.
- **Environmental thwarts**: Zero-sum internal competition, stack ranking, social exclusion, and treating people as disposable instruments.
- **Diagnostic query**: "Does the actor feel respected and valued as a whole person, or merely as a production unit?"

## Controlling vs informational feedback triage matrix

Cognitive Evaluation Theory (CET) states that every feedback event has an informational aspect and a controlling aspect. The dominant aspect determines the motivation outcome.

| Feedback dimension | Informational feedback (autonomy-supportive) | Controlling feedback (autonomy-thwarting) |
|---|---|---|
| **Primary objective** | Deliver objective effectance data to aid mastery | Direct behavior toward an externally mandated target |
| **Linguistic framing** | Descriptive, neutral, objective: "The query took 420ms; index missing." | Prescriptive, coercive: "You must optimize this query immediately." |
| **Evaluation standard** | Self-referenced mastery or physical system criteria | Normative comparison against peers or arbitrary quotas |
| **Delivery context** | Requested by actor or embedded in ambient telemetry | Imposed unexpectedly during formal surveillance checkpoints |
| **Attribution focus** | Strategy, effort, and technical mechanics | Personal character, obedience, or innate talent |
| **Reward linkage** | Decoupled from compensation; feedback is self-contained | Tied to bonuses, status badges, or termination threats |
| **Impact on PLOC** | Keeps locus of causality internal to the actor | Pushes locus of causality outside to the evaluator |
| **Impact on competence** | Strengthens genuine competence via clear operational signals | Produces anxiety; competence becomes contingent on pleasing authority |
| **Net motivation result** | Sustains or elevates intrinsic and integrated motivation | Degrades intrinsic motivation into external or introjected regulation |

## Toxic gamification and Goodhart triggers

Applying game mechanics to non-game work environments frequently backfires by replacing intrinsic interest with brittle external contingencies.

```
Gamification design check:
├── Does the mechanic enforce consecutive daily participation (streaks)?
│   └── YES -> THREAT: High introjected guilt. When broken, causes churn.
│              Fix: Replace streaks with cumulative volume or milestone logs.
├── Does the mechanic publish public rank comparisons (leaderboards)?
│   └── YES -> THREAT: Zero-sum competition, ego-involvement, metric gaming.
│              Fix: Make progress private; show self-referenced growth curves.
├── Does the mechanic award points for baseline desired behaviors?
│   └── YES -> THREAT: Overjustification effect; baseline behavior halts if points stop.
│              Fix: Remove points; provide functional telemetry on real impact.
└── Does the mechanic use artificial timers or countdowns?
    └── YES -> THREAT: External pressure spikes cortisol and reduces solution quality.
               Fix: Allow self-paced execution with milestone commitments.
```

### Goodhart distortion catalog

1. **Daily commit streaks**: Intended to build coding habit. Result: Micro-commits, whitespace edits, and avoidance of deep architectural branches that span days. Need thwarted: Autonomy.
2. **Public bug-bounty leaderboards**: Intended to catch defects. Result: Engineers stockpile low-severity bugs, split single bugs into multiple reports, and avoid helping peers fix root causes. Need thwarted: Relatedness and Competence.
3. **Customer satisfaction score quotas**: Intended to measure service quality. Result: Support staff beg customers for five-star ratings and avoid complex tickets that require difficult interactions. Need thwarted: Autonomy and Competence.
4. **Lines of code or PR velocity targets**: Intended to measure output volume. Result: Bloated boilerplate, premature PR splitting, and refusal to invest in refactoring or documentation. Need thwarted: Competence.

## Early warning signs of need thwarting

Need thwarting produces distinct behavioral pathologies that signal systemic decay before project metrics drop.

- **Acute vitality depletion**: Actor reports mental exhaustion despite low physical exertion. Work sessions feel like pushing against heavy resistance. Output is punctuated by sudden escapes into distraction. Cause: Chronic introjection and self-coercion.
- **Oppositional defiance**: Actor ignores reasonable advice, delays execution deliberately, or complies with absurd literalism. Cause: Defense mechanism against heavy surveillance and micro-management.
- **Compensatory rigidity**: Actor obsesses over procedural minutiae, formats documents compulsively, and panics when edge cases disrupt strict checklists. Cause: Competence thwarting; the actor clings to trivial control to ward off feeling ineffective.
- **Extrinsic substitute seeking**: Actor fixates on job titles, office status symbols, compensation tiers, or public praise. Cause: Chronic relatedness or autonomy starvation; the individual substitutes superficial social tokens for basic psychological nutriments.
- **Somatic avoidance**: Actor experiences headaches, digestive upset, or insomnia before regular project reviews. Cause: Severe evaluative threat and controlling feedback cycles.
