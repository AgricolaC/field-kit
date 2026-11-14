# Glossary: self-determination theory

Canonical definitions of foundational concepts from Richard M. Ryan & Edward L. Deci's "Self-Determination Theory: Basic Psychological Needs in Motivation, Development, and Wellness" (2017), arranged alphabetically.

### Amotivation
The state of lacking intentionality and motivation to act. Behavior is either absent or executed without intent, characterized by feelings of incompetence, lack of value, or perceived uncontrollability.
- *Operational formulation*: Zero intentional regulation ($PLOC = \text{impersonal}$). The actor perceives no contingency between action and outcome, or lacks the capacity to attain the outcome.
- *Operational example*: A developer assigned to maintain an undocumented, deprecated monolithic service with no tests, who sits paralyzed at their desk because every modification introduces silent regressions.
- *Failure mode*: Treating amotivation as mere laziness or moral failure rather than diagnosing underlying deficits in perceived competence or task value.

### Autonomy
The experience of volition, self-governance, and wholehearted endorsement of one's actions. An autonomous actor experiences themselves as the author of their life, acting in accordance with integrated values and authentic interests.
- *Operational formulation*: High perceived autonomy ($PLOC = \text{internal}$). Autonomy is distinct from total independence; an individual can autonomously choose to depend on others, adhere to collective standards, or follow instructions if they genuinely endorse the underlying rationale.
- *Operational example*: An engineer choosing to refactor a complex database query because they deeply value system performance and stability, without needing external pressure or monitoring.
- *Failure mode*: Equating autonomy with rugged individualism or detached self-reliance. Forcing someone to work in total isolation without guidance or support violates relatedness and competence while calling it autonomy.

### Basic Psychological Needs Theory (BPNT)
A core mini-theory within Self-Determination Theory specifying that psychological health, optimal development, and integrity require the ongoing satisfaction of three basic psychological nutriments: autonomy, competence, and relatedness.
- *Operational formulation*: Human thriving is a function of need satisfaction across all three domains ($Wellness = f(Autonomy, Competence, Relatedness)$). Depriving or actively thwarting any single need predictably yields ill-being, defensiveness, and psychological distress.
- *Operational example*: An engineering team structured around psychological safety, clear technical feedback, and broad architectural freedom consistently outperforms teams driven by stack ranking and punitive deadlines.
- *Failure mode*: Treating psychological needs as socially conditioned learned desires (like money or fame) rather than innate biological and psychological nutriments essential for human functioning.

### Causality Orientations
General personality orientations that describe how individuals orient to environments to initiate and regulate behavior. Ryan and Deci identify three distinct orientations: Autonomy orientation (seeking out challenges and acting from interest), Controlled orientation (fixating on external rewards, deadlines, and social approval), and Impersonal orientation (feeling ineffective, anxious, and lacking control).
- *Operational formulation*: Stable individual differences in motivational regulation across diverse life domains, shaping how an actor interprets identical environmental signals.
- *Operational example*: When given an open-ended research spike, an autonomy-oriented engineer explores novel architectures with curiosity, whereas a control-oriented engineer asks what minimum deliverable is needed to satisfy management.
- *Failure mode*: Assuming all individuals react identically to open-ended autonomy. Highly control-oriented actors initially experience anxiety without structure and need clear scaffolding to transition.

### Cognitive Evaluation Theory (CET)
A mini-theory within SDT that focuses specifically on intrinsic motivation and explains how external events (rewards, deadlines, feedback, surveillance) impact intrinsic interest through their functional significance.
- *Operational formulation*: External events carry two primary psychological aspects: an informational aspect (which communicates effectance and competence) and a controlling aspect (which pressures compliance and shifts causality outside). Intrinsic motivation rises if the informational aspect dominates and drops if the controlling aspect dominates.
- *Operational example*: A code review that highlights an elegant algorithmic pattern strengthens intrinsic joy in coding; a code review that threatens performance review ratings turns coding into external compliance.
- *Failure mode*: Assuming praise is always beneficial. Praise that uses controlling language ("Good job, you did just as you were told") damages intrinsic motivation by reinforcing an external locus of control.

### Competence
The feeling of mastery, effectiveness, and capacity to operate on and navigate one's physical and social environment. It involves exercising, expanding, and expressing one's capabilities.
- *Operational formulation*: Experiencing effectance in action, supported by optimal challenge, clear feedback loops, and actionable pathways for skill acquisition.
- *Operational example*: A systems programmer working on a complex distributed consensus algorithm with immediate local unit test feedback that confirms step-by-step progress.
- *Failure mode*: Confusing competence with static perfection. True competence requires optimal challenge; assigning trivial, effortless tasks does not satisfy the need for competence and produces boredom.

### External Regulation
The least autonomous form of extrinsic motivation, in which behavior is driven entirely by external contingencies such as material rewards, avoiding punishments, or complying with authoritative demands.
- *Operational formulation*: Pure external locus of causality ($PLOC = \text{external}$). Behavior occurs only while the external contingency is active and stops the moment surveillance or compensation is removed.
- *Operational example*: An employee filling out tedious daily time tracking sheets solely because failure to submit by 5 PM results in an automated reprimand email to their supervisor.
- *Failure mode*: Relying on external regulation for complex, creative, or safety-critical work. External regulation produces compliance shortcuts, rule beating, and zero spontaneous error reporting.

### Identified Regulation
A self-determined form of extrinsic motivation in which the actor consciously values the activity and personally endorses its utility, accepting it as personally important.
- *Operational formulation*: Somewhat internal locus of causality ($PLOC = \text{somewhat internal}$). The activity is still instrumental (performed to achieve a separate outcome), but the actor engages willingly without external coercion or introjected guilt.
- *Operational example*: A developer methodically writing comprehensive end-to-end integration tests because they believe deeply that automated tests protect users from production outages, even if writing tests is not inherently fun.
- *Failure mode*: Mistaking identified regulation for intrinsic motivation. Identified behavior requires continuous cognitive endorsement of the goal, whereas intrinsic motivation is driven by spontaneous immediate enjoyment of the activity itself.

### Integrated Regulation
The most mature and self-determined form of extrinsic motivation, occurring when an identified value or behavior is brought into complete harmony and synthesis with the individual's core values, beliefs, and other identities.
- *Operational formulation*: Fully internal locus of causality ($PLOC = \text{internal}$). The behavior is autonomous and unconflicted, fully aligned with the total self-system.
- *Operational example*: A security researcher conducting rigorous fuzzing and code auditing because integrity, safety, and scientific thoroughness are inseparable from their professional identity.
- *Failure mode*: Believing integration can be forced rapidly. Full integration requires deep cognitive and emotional reflection over time; external systems cannot mandate integrated regulation.

### Internal Locus of Causality
The psychological perception that one's actions originate from within the self, driven by personal choice, values, or interest, rather than being compelled by external forces or internal compulsions.
- *Operational formulation*: Experiencing the self as the primary causal agent of action ($I\text{-PLOC}$). Associated with high agency, cognitive flexibility, persistence, and subjective vitality.
- *Operational example*: A designer iterating on a typography system because they are personally captivated by typographical balance and want to solve the problem for its own sake.
- *Failure mode*: Assuming internal locus of causality means operating without constraints. A person can operate with an internal locus of causality while respecting physical constraints and project boundaries if they understand and endorse them.

### Intrinsic Motivation
The innate propensity to engage in an activity purely for the spontaneous interest, curiosity, excitement, and enjoyment inherent in the activity itself.
- *Operational formulation*: Internal locus of causality ($PLOC = \text{internal}$) driven by non-instrumental curiosity and play. The activity is its own reward.
- *Operational example*: A programmer spending a weekend building a toy compiler or emulator simply to explore how instruction sets execute, without any intent to monetize or display the project.
- *Failure mode*: Assuming intrinsic motivation can be bought or maintained with money. Attaching performance-contingent bonuses to an intrinsically motivated activity reliably triggers the overjustification effect.

### Introjected Regulation
A controlled form of extrinsic motivation in which the individual adopts external demands and values without fully internalizing them, enforcing compliance through internal pressures such as guilt, shame, anxiety, and contingent self-esteem.
- *Operational formulation*: Somewhat external locus of causality ($PLOC = \text{somewhat external}$). The person acts to avoid internal punishment (self-reproach, shame) or to attain internal rewards (pride, feeling worthy).
- *Operational example*: A founder working 90 hours a week not out of passion, but because taking a day off makes them feel worthless, lazy, and terrified of falling behind peers.
- *Failure mode*: Celebrating introjection as high drive or dedication. Introjected motivation produces severe emotional volatility, perfectionism, chronic ego depletion, and eventual burnout.

### Motivation Crowding Out
The economic and psychological phenomenon in which the introduction of extrinsic incentives (cash payments, prizes, fines) decreases an individual's pre-existing intrinsic motivation to perform a task.
- *Operational formulation*: Introducing an external contingency $\Delta R_{\text{ext}} > 0$ causes a net decline in intrinsic effort ($\Delta M_{\text{int}} < 0$), resulting in lower total effort when the extrinsic incentive is modest.
- *Operational example*: Daycare centers introducing a small financial fine for parents picking up children late; late pickups increased because parents treated the fine as a price that bought off their internal moral obligation.
- *Failure mode*: Believing extrinsic rewards and intrinsic motivation are additive. In reality, extrinsic rewards often displace and cannibalize intrinsic motivation.

### Organismic Integration Theory (OIT)
A mini-theory within SDT that details the continuum of extrinsic motivation and explains the psychological processes through which non-intrinsically motivated behaviors become internalized and integrated into the self.
- *Operational formulation*: Motivation is structured as a developmental spectrum from amotivation, to external regulation, introjected regulation, identified regulation, integrated regulation, and intrinsic motivation.
- *Operational example*: Tracking how a student transitions from studying to avoid parental grounding (external) to studying to become a physician (identified), and eventually studying out of medical curiosity (integrated and intrinsic).
- *Failure mode*: Treating motivation as a simple binary dichotomy of intrinsic versus extrinsic. Failing to recognize identified and integrated regulation as highly effective, autonomous forms of extrinsic motivation.

### Overjustification Effect
The behavioral phenomenon where giving an external reward for an activity that was already intrinsically rewarding leads to a decrease in intrinsic interest once the reward is discontinued.
- *Operational formulation*: When an external reward is made salient, the actor attributes their motivation to the reward rather than to the task itself, shifting their perceived locus of causality from internal to external.
- *Operational example*: Children who enjoy drawing freely are promised a shiny certificate for drawing; once the certificate program ends, they spend significantly less time drawing voluntarily than children who were never offered rewards.
- *Failure mode*: Believing that unexpected or non-contingent recognition produces overjustification. The overjustification effect is triggered primarily by expected, task-contingent, and performance-contingent tangible rewards.

### Relatedness
The universal psychological need to feel connected with others, to care and be cared for, to have a sense of belonging with individuals and within a community, and to feel that one matters to the collective.
- *Operational formulation*: Experiencing authentic social connection, mutual vulnerability, and communal belonging, free from transactional exploitation.
- *Operational example*: An engineering team where members can openly discuss production incidents, admit knowledge gaps, and ask for pairing without fear of ridicule or status loss.
- *Failure mode*: Limiting relatedness to superficial cheerfulness or enforced corporate team-building events, which often feel coercive and thwart autonomy.

### Vitality
The subjective feeling of being alive, alert, energized, and possessing personal psychological vigor. It is not merely physical energy, but energy that is volitionally accessible and self-congruent.
- *Operational formulation*: Available psychological energy ($E_{\text{vitality}}$) that co-varies with basic psychological need satisfaction. Autonomous actions preserve or increase vitality, whereas controlled actions drain it.
- *Operational example*: Leaving an intense four-hour coding session on a difficult, self-chosen problem feeling invigorated and clear-headed rather than exhausted.
- *Failure mode*: Conflating subjective vitality with physiological arousal driven by stimulants, caffeine, or panic. Stimulant-induced arousal is accompanied by tension and subsequent crashes, while autonomous vitality is calm, focused, and restorative.
