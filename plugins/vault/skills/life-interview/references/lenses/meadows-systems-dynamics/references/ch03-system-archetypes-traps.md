# Chapter 3: System archetypes and traps: why systems surprise us

## Core idea
Systems surprise human operators because our intuition defaults to linear, static, and disconnected models. System archetypes are recurring structural traps where individually rational actors, operating under bounded rationality, generate collective systemic ruin.

## Frameworks introduced

### The 8 Meadows archetypes

#### 1. Policy resistance (Fixes that fail)
When multiple actors with conflicting goals pull the same stock toward different setpoints. The harder any single actor pushes, the harder the other actors push back, resulting in massive energy dissipation and zero net movement.
- *Remedy*: Let go. Bring conflicting actors together to identify overarching shared goals, or release artificial constraints that fuel competition.

#### 2. Tragedy of the commons
When an open-access, depletable resource is shared among multiple independent users. Each user captures 100% of the benefit of additional extraction while distributing the fractional cost of depletion across all users, guaranteeing resource collapse.
- *Remedy*: Educate and exhort (weakest); privatize the resource boundary so costs fall on owners; or establish collective governance with enforceable, metered quotas.

#### 3. Drift to low performance (Eroding goals)
When a balancing feedback loop compares actual performance to a historical average rather than an absolute standard. As performance slips due to external shocks, the expected standard slips too, creating a slow downward spiral (the boiling frog).
- *Remedy*: Anchor performance targets to absolute physical metrics or best historical benchmarks, regardless of recent downturns.

#### 4. Escalation
When two actors seek to outdo each other, matching and exceeding the other's perceived threat or investment. Each actor's balancing loop treats the other's state as a moving target, forming a joint reinforcing runaway loop.
- *Remedy*: Refuse to compete; negotiate an explicit ceiling; or make a verifiable unilateral concession to reverse the spiral.

#### 5. Success to the successful (Competitive exclusion)
When the winner of an initial competition is awarded additional resources that mathematically increase their odds of winning subsequent rounds. This positive feedback loop produces monopolies and extinguishes diversity.
- *Remedy*: Level the playing field; enforce progressive taxation or antitrust breakups; establish separate non-competing niches.

#### 6. Shifting the burden to the intervenor (Addiction)
When an external solution (the intervenor) is applied to relieve the acute symptoms of a problem without solving the root cause. The quick fix reduces pressure to maintain indigenous corrective mechanisms, causing native capacity to atrophy.
- *Remedy*: Avoid the intervention; if already dependent, plan a gradual withdrawal of the intervenor while aggressively rebuilding internal self-regulation.

#### 7. Rule beating
When actors comply with the explicit letter of a rule while systematically destroying its intended purpose. Occurs when rules are rigid, prescriptive, and misaligned with operational reality.
- *Remedy*: Redesign rules around operational intent rather than mechanical metrics; reward outcomes rather than procedural checkboxes.

#### 8. Seeking the wrong goal (Goal displacement)
When an organization rigorously measures and optimizes an imperfect proxy indicator, confusing the indicator with the actual systemic purpose (Goodhart's Law).
- *Remedy*: Define goals and metrics that reflect true functional health rather than easily countable proxies.

## Key concepts

- **Bounded rationality**: The inescapable limitation that actors possess only localized, delayed, and imperfect information, causing globally irrational behavior despite sound individual logic.
- **Indigenous capacity**: The internal balancing feedback mechanisms that allow a system to regulate, heal, and sustain itself without external subsidies.
- **Addiction trap**: The structural erosion where an external crutch lowers the perceived need for internal effort, cementing permanent dependence.
- **The commons boundary**: The physical or legal perimeter that distinguishes eligible users from ineligible external free-riders.

## Anti-patterns

- **Moral exhortation in a commons**: Pleading with users to voluntarily limit their resource extraction. Ethical users self-restrain while ruthless extractors expand, accelerating both resource ruin and the economic extinction of conscientious actors.
- **Doubling down on beaten rules**: Adding more inspectors and harsher punishments to an evasion-prone policy. This triggers an adversarial arms race of increasingly ingenious workarounds.
- **Permanent emergency interventions**: Allowing a temporary hotfix, manual script, or external consultant to become a permanent operational dependency without restoring the core subsystem.

## Worked example / scenario

### Infrastructure reliability: shifting the burden to the auto-restart script
A software engineering organization operates a high-throughput API gateway written in Go that suffers from an unhandled memory leak.

#### 1. Baseline symptom
Under heavy sustained load, gateway nodes gradually consume available RAM until the operating system Out-Of-Memory (OOM) killer terminates the process, causing dropped requests and alert fatigue.

#### 2. The quick fix (Intervenor balancing loop)
The infrastructure operations team writes an automated health-check script:
- Every 60 seconds, the script checks memory utilization.
- If memory exceeds 80%, the script issues a graceful process restart.
- Restarts take 1.2 seconds, and traffic shifts seamlessly to other cluster instances.
- *Immediate result*: OOM crashes drop to zero. The on-call alerts stop firing. Management considers the problem resolved.

#### 3. The structural atrophy
- Because alerts stopped firing, the application engineering team cancels the scheduled memory profiling investigation and redirects capacity to shipping new business features.
- Over the next six months, three additional memory leaks are introduced into the codebase.
- The auto-restart script now triggers every 8 minutes per node instead of once per week.
- Total memory efficiency of the fleet degrades by 400%, but this is hidden because the script resets nodes continuously.

#### 4. The catastrophic collapse
On the annual peak traffic day, external request volume surges by 300%:
1. Memory on all nodes crosses 80% simultaneously within 3 minutes of traffic arrival.
2. The auto-restart script terminates 70% of the cluster instances at the same moment.
3. The remaining 30% of instances receive the full unbuffered incoming traffic load, saturating immediately and crashing before completing restarts.
4. Restarting instances enter a crash loop due to cold connection pool initialization, taking down the entire platform for four hours during peak revenue generation.

#### 5. Remediation protocol
1. **Remove the crutch incrementally**: Configure the restart script to run only as a catastrophic fail-safe at 95% memory, and emit a high-severity alert on every execution.
2. **Re-engage native feedback**: Mandate that application engineers who own the API gateway join the on-call pager rotation for memory exhaustion alerts.
3. **Rebuild indigenous capacity**: Allocate two full sprints for heap dumps, profiling, and fixing the memory leak root causes in the codebase.

## Key takeaways
1. Systemic traps are structural configurations, not moral failures. Changing participants changes nothing if the feedback topology remains intact.
2. External fixes weaken internal capabilities. Interventions must be designed with explicit exit criteria from day one.
3. A commons cannot be sustained by goodwill alone. Preservation requires measurable boundaries and mutually agreed enforcement.

## Connects to
- [ch02-feedback-loops-delays.md](ch02-feedback-loops-delays.md): The reinforcing and balancing loops that form archetypes.
- [ch04-twelve-leverage-points.md](ch04-twelve-leverage-points.md): Using high-leverage points to dismantle systemic traps.
- [patterns.md](../patterns.md): Pattern 4 (Archetype Remediation Playbook).
