# Chapter 3: Controlling versus informational feedback

## Core idea
External events, such as rewards, deadlines, evaluation, and feedback, modulate intrinsic motivation through their functional significance. When events are experienced as controlling, they shift the perceived locus of causality outward and undermine intrinsic motivation. When experienced as informational, they affirm competence within an autonomous context and sustain intrinsic drive.

## Frameworks introduced

### Cognitive Evaluation Theory (CET) propositions
Cognitive Evaluation Theory explains the precise psychological mechanisms through which environmental inputs impact intrinsic motivation:
- **Proposition 1 (Locus of Causality)**: External events that promote an external perceived locus of causality ($E\text{-PLOC}$), such as tangible rewards or surveillance, undermine intrinsic motivation by thwarting the need for autonomy. Events that maintain or cultivate an internal perceived locus of causality ($I\text{-PLOC}$) maintain or elevate intrinsic motivation.
- **Proposition 2 (Perceived Competence)**: External events that elevate perceived competence strengthen intrinsic motivation, provided that the activity occurs within an autonomy-supportive context. Competence feedback delivered in a controlling context does not strengthen intrinsic interest because autonomy remains thwarted.
- **Proposition 3 (Functional Significance)**: Every environmental event possesses three potential aspects:
  1. *Informational aspect*: Conveys effectance-relevant feedback, providing objective data that facilitates mastery.
  2. *Controlling aspect*: Pressures the individual to think, feel, or behave in a specified manner, demanding compliance.
  3. *Amotivating aspect*: Conveys incompetence or lack of control, signaling that effective action is unattainable.
  The net effect on motivation is determined by whichever aspect is psychologically salient to the actor.

### The Deci, Koestner, and Ryan (1999) reward taxonomy
A landmark meta-analysis of 128 laboratory experiments established how different reward structures systematically impact intrinsic motivation:

```
Rewards Hierarchy & Impact on Intrinsic Motivation:
├── Verbal Rewards (Praise)
│   ├── Informational Framing -> POSITIVE (+): Strengthens intrinsic motivation.
│   └── Controlling Framing   -> NEGATIVE (-): "You did well, just as you should."
│
└── Tangible Rewards (Cash, Badges, Gifts)
    ├── Unexpected (After task completion) -> NEUTRAL: Minimal impact on PLOC.
    └── Expected (Promised in advance)
        ├── Task-Noncontingent (For attendance) -> NEUTRAL to SLIGHT NEGATIVE.
        ├── Engagement-Contingent (For doing task) -> NEGATIVE (-0.40 d).
        ├── Completion-Contingent (For finishing task) -> NEGATIVE (-0.36 d).
        └── Performance-Contingent (For hitting benchmark) -> STRONGLY NEGATIVE (-0.28 d; severe drop in free-choice persistence).
```

### The motivation crowding out invariant
When an expected, contingent external incentive is applied to an activity that individuals already find interesting or intrinsically worthwhile, the incentive systematically displaces internal motivation. When the incentive is subsequently withdrawn, behavioral persistence drops below the pre-incentive baseline. The activity has been redefined from play or craftsmanship into paid labor.

## Key concepts

- **Functional significance**: The subjective psychological meaning an individual attributes to an environmental event, evaluating whether it primarily supports competence or demands compliance.
- **Overjustification effect**: The cognitive process where an actor attributes their participation in an interesting task to an external reward rather than internal curiosity, eroding self-determined motivation.
- **Free-choice paradigm**: The standard experimental protocol in SDT research. Participants engage with a task under various reward or feedback conditions, after which the experimenter leaves the room for an unannounced 8-minute period. Time spent voluntarily engaging with the task during this unmonitored window measures true intrinsic motivation.
- **Controlling language**: Words and phrases that communicate external demand and evaluation (*must*, *should*, *have to*, *ought to*, *you are required to*), which trigger an external PLOC even when embedded in compliments.
- **Surveillance effect**: The observable collapse in creativity, cognitive exploration, and intrinsic interest that occurs when an actor knows their actions are being actively monitored or logged by an evaluator.

## Anti-patterns

- **The bug bounty trap**: Introducing per-defect cash bounties to an internal software engineering team. Engineers stop writing tests that prevent bugs, hoard defect discoveries to claim bounties, and refuse to help teammates debug issues without compensation.
- **Controlling praise**: Congratulating a colleague with evaluative conditions: "Great job delivering that microservice on time; that is exactly how our senior developers should perform." The inclusion of "should" shifts the focus from competence to compliance, inducing introjected anxiety.
- **Streak gamification**: Using consecutive-day completion counters with punitive reset penalties (e.g. Duolingo-style streak freezes or GitHub commit chains). Once the streak breaks due to illness or unavoidable travel, the user experiences acute shame followed by total abandonment of the platform.
- **Forced-distribution ranking**: Grading employees on a fixed bell curve (stack ranking). This converts peer interactions into zero-sum battles, destroying relatedness and forcing engineers to conceal architectural problems to protect their personal percentile ranking.

## Worked example / scenario

### Converting an open-source bug triage system from controlling bounties to informational telemetry
A major open-source infrastructure tool suffered from a backlog of 800 unaddressed GitHub issues. Maintainers were overwhelmed.

#### 1. The failed controlling intervention
The foundation launched a bounty initiative: $50 paid via an automated platform for every issue marked closed with a merged PR.
- *Observable result*: Within three weeks, the repo was flooded with low-quality PRs. Contributors submitted micro-fixes that resolved superficial documentation typos while ignoring deep race conditions. Malicious contributors created synthetic issues simply to close them. Maintainer review time tripled. When the foundation's bounty budget was exhausted after two months, external pull requests plummeted by 85% compared to the pre-bounty historical average. The community's intrinsic motivation had been crowded out.

#### 2. The informational feedback redesign
The maintainers eliminated all monetary bounties and redesigned the project's feedback architecture around Cognitive Evaluation Theory:
1. *Eliminating the controlling contingency*: Bounties were completely terminated. Maintainers published a transparent letter acknowledging that cash incentives had distorted the community's cooperative craft.
2. *Implementing informational telemetry*:
   - They built an automated CLI tool that tested PRs locally in under 3 seconds, giving contributors immediate, granular diagnostics on concurrency, memory allocations, and test coverage.
   - They published an interactive architectural dependency map showing exactly how different subsystems interconnected.
3. *Supporting competence and authorship*:
   - Rather than paying for closed tickets, maintainers created an explicit contributor progression ladder based on code review expertise and subsystem stewardship.
   - Release notes prominently attributed architectural innovations to individual contributors by name, detailing the precise technical problem they solved.
4. *Autonomy in issue selection*: Contributors were encouraged to claim open RFCs based on their personal technical interests, with core maintainers acting as pair-programming mentors rather than gatekeeping auditors.

#### 3. The 6-month outcome
- PR volume returned to organic levels and exceeded pre-bounty averages by 40%.
- Average diff quality increased significantly; contributors tackled complex distributed consensus edge cases without financial compensation.
- Three long-term community contributors advanced to full co-maintainer status.

## Key takeaways
1. Performance-contingent tangible rewards reliably crowd out intrinsic motivation for heuristic, creative, and problem-solving tasks.
2. Feedback supports motivation only when it delivers objective effectance information without prescriptive, coercive language.
3. Surveillance and monitoring immediately shift an actor's perceived locus of causality outward, reducing exploratory risk-taking.
4. Unexpected, non-contingent appreciation does not undermine intrinsic motivation because it cannot be anticipated as a transactional payoff.

## Connects to
- [ch01-three-basic-needs.md](ch01-three-basic-needs.md): The basic psychological need for autonomy that is thwarted by controlling contingencies.
- [ch02-organismic-integration-continuum.md](ch02-organismic-integration-continuum.md): How external rewards arrest development at the stage of external regulation.
- [ch05-designing-autonomous-environments.md](ch05-designing-autonomous-environments.md): Protocols for delivering informational feedback in teams.
- [cheatsheet.md](../cheatsheet.md): Controlling vs informational feedback triage matrix.
- [patterns.md](../patterns.md): Pattern 3 (Feedback De-Controlling Protocol).
- [glossary.md](../glossary.md): Canonical definitions of CET, Overjustification Effect, and Motivation Crowding Out.
