# Cheatsheet: systems dynamics and leverage points

Operational judgment rules, decision trees, archetypes diagnostic matrix, and the 12 leverage points hierarchy from Donella Meadows (2008).

## Fast judgment rules

- **When a system oscillates wildly around a setpoint**, reduce controller gain or shorten information lags, because delayed balancing loops inevitably overshoot when correction is aggressive.
- **When actors game or beat the rules**, redesign the boundary incentives around the underlying system purpose instead of adding compliance audits, because actors optimize within rules rather than conforming to intent.
- **When a shared resource collapses under load**, partition the resource into private holdings or establish collective governance with enforceable quotas, because unmetered commons make individual extraction profitable while spreading exhaustion costs to all.
- **When standards steadily degrade**, anchor performance targets to absolute physical benchmarks or historical bests instead of recent averages, because relative metrics generate drift to low performance.
- **When two parties escalate retaliatory spend**, negotiate an explicit ceiling or make a verifiable unilateral concession, because unchecked escalation consumes the total stock of both parties.
- **When a system becomes chronically dependent on an external fix**, gradually scale back the external intervention while repairing indigenous feedback loops, because shifting the burden atrophies native self-regulation.
- **When repeated parameter adjustments fail to alter behavior**, inspect information links, rule definitions, and system goals, because numbers rarely alter the underlying feedback architecture.
- **When a stock fails to respond to increased investment**, audit for the limiting input factor, because growth rate is governed by the scarcest resource (Liebig's Law of the Minimum), not the most abundant one.

## Decision trees and flowcharts

### Diagnosing broken feedback loops

```
Is the target stock behaving as intended?
├── YES -> Monitor buffer levels and flow volatility.
└── NO
    ├── Is the stock growing or collapsing exponentially?
    │   ├── YES -> Unchecked reinforcing loop active.
    │   │          ├── Can you weaken the positive feedback gain?
    │   │          │   ├── YES -> Reduce loop gain (e.g. tax gains, cap compounding rates).
    │   │          │   └── NO  -> Introduce a balancing loop before physical limits trigger collapse.
    │   │          └── Are limits approaching?
    │   │              └── YES -> Prepare for non-linear crash or overshoot.
    │   └── NO (Behavior is stagnant, erratic, or oscillating)
    │       ├── Is the stock stagnant despite large inflow increases?
    │       │   ├── Check outflows: Is an unmetered outflow balancing the inflow?
    │       │   │   └── YES -> Plug the leak or close the boundary.
    │       │   └── Check limiting factors: Is another essential input exhausted?
    │       │       └── YES -> Supply the limiting nutrient or decouple dependency.
    │       └── Is the stock oscillating around a setpoint?
    │           └── Follow the oscillation diagnostic tree below.
```

### Diagnosing and damping oscillations

```
Stock exhibits cyclical swings around setpoint:
├── Step 1: Measure loop delay components
│   ├── Information lag (time to detect stock change)
│   ├── Decision lag (time to calculate corrective action)
│   └── Delivery lag (time for altered flow to alter physical stock)
│
├── Step 2: Compare total delay (tau) to corrective response time (T_r)
│   ├── tau << T_r  -> System is stable. Oscillation is driven by external rhythmic driving force.
│   │                  Action: Buffer input flow variations.
│   ├── tau ~= T_r  -> Damped oscillation. System will settle after multiple cycles.
│   │                  Action: Halve controller gain to eliminate ringing.
│   └── tau >> T_r  -> Sustained or explosive oscillation (hunting).
│                      Action: Execute Damping Recipe:
│                      1. Lengthen response time (lower actuator gain).
│                      2. Shorten information pipeline (real-time telemetry).
│                      3. Expand buffer capacity to absorb delivery delays.
```

## The 12 leverage points hierarchy

Meadows ranks leverage points in reverse order of power. Interventions near the bottom (#12 to #10) change numbers without altering structure. Interventions near the top (#6 to #1) alter information, rules, and system purpose.

| Rank | Leverage point | Systemic mechanism | Common failure trap | Concrete operational intervention |
|---|---|---|---|---|
| #12 | Parameters, numbers, constants | Subsidies, taxes, standards, batch sizes, retry limits. | 99% of effort spent here; changes numbers without altering loop structure. | Adjust parameters only to match physical realities, not to fix structural failure. |
| #11 | Buffers | Sizes of stabilizing stocks relative to their throughput flows. | Expanding buffers too large causes sluggishness; shrinking buffers destroys resilience. | Size buffer stocks to absorb 2x to 3x worst-case delivery delay variance without overflow. |
| #10 | Stock-and-flow structures | Physical layout, piping, network topology, road grids. | Attempting to rebuild physical structure after deployment; prohibitive capital cost. | Design physical routing for modularity and minimal pipeline delay before construction. |
| #9 | Delays | Time elapsed before information is sensed, processed, and actuated. | Demanding faster actuation while information is stale, triggering severe hunting. | Shorten reporting lags; if delays are physically fixed, slow down decision frequency. |
| #8 | Balancing feedback loops | Strength of corrective negative feedback relative to shocks. | Missing emergency mechanisms; failing to protect watchdog loops. | Build automated circuit breakers, health checks, and restoration loops. |
| #7 | Reinforcing feedback loops | Gain factor driving positive feedback compounding. | Allowing reinforcing loops to run unchecked until physical boundary collapse. | Impose progressive taxes, anti-trust breakups, rate limits, or compounding caps. |
| #6 | Information flows | Structure of who does and does not have access to data. | Keeping data siloed; shielding decision-makers from consequences of actions. | Place meters where decisions happen (e.g. electric meter in hallway; latency in UI). |
| #5 | Rules | Incentives, punishments, constraints, and operating boundaries. | Layering bureaucratic enforcement over badly structured rules (invites rule beating). | Redesign boundary rules so individual rational choices align with collective welfare. |
| #4 | Self-organization | Capacity of the system to add, modify, or evolve its own structure. | Enforcing uniform central rigidity; suppressing local experimentation. | Preserve genetic diversity, code extensibility, open APIs, and localized autonomy. |
| #3 | Goals | The overarching purpose or objective function of the system. | Optimizing a proxy metric (e.g. GNP, lines of code) that subverts actual purpose. | Redefine system objective function to measure system health, stability, and durability. |
| #2 | Paradigms | The shared cultural and mental models out of which the system arises. | Arguing with entrenched paradigm defenders using parameters instead of anomalies. | Point out model contradictions, expose hidden assumptions, build working alternatives. |
| #1 | Transcending paradigms | Staying unattached to any single mental model; radical flexibility. | Dogmatic attachment to systems thinking itself as an absolute ideology. | Treat all models as provisional lenses; pivot frameworks when systemic context shifts. |

## System archetypes diagnostic matrix

| Archetype | Diagnostic symptoms | Underlying loop dynamics | Failure mode / trap | Operational remedy |
|---|---|---|---|---|
| **Policy resistance** (Fixes that fail) | Interventions produce initial relief followed by reversion to old state; participants work harder with zero net change. | Multiple balancing loops with contradictory goals pull the same stock toward different targets. | Increasing enforcement pressure triggers equal and opposite resistance from other actors. | Bring all stakeholders together; identify shared goals; release conflicting constraints. |
| **Tragedy of the commons** | Shared resource degrades over time; each user acknowledges degradation but continues increasing usage. | Reinforcing loop of individual gain coupled to an unmetered shared stock; balancing feedback is diluted across all users. | Relying on moral exhortation; users who self-restrain are economically erased by defectors. | Privatize access boundaries or establish collective governance with monitored, binding quotas. |
| **Drift to low performance** (Eroding goals) | System performance steadily decays over time while participants insist standards are being upheld. | Balancing loop where the desired setpoint is continually updated based on degraded past performance. | Comparing current state to recent mediocre history instead of absolute standards (boiling frog). | Anchor performance targets to absolute physical metrics or historical peak benchmarks. |
| **Escalation** | Two competitors enter a spiral of matching and exceeding each other's aggressive moves. | Two balancing loops where each actor's corrective action elevates the target setpoint for the other actor. | Escalation loop burns all available resource stocks until mutual exhaustion or systemic ruin. | Negotiate an enforceable ceiling, switch to cooperative games, or make a unilateral concession. |
| **Success to the successful** (Winner-take-all) | Initial winner receives greater resources, widening the competitive advantage until monopoly occurs. | Two reinforcing loops tied to a shared reward stock; winning allocates more capacity to win again. | Market diversity collapses; secondary participants become unviable regardless of merit. | Level the playing field: implement progressive handicaps, antitrust breakups, or niche segregation. |
| **Shifting the burden** (Addiction / Dependence) | A symptom is treated with an external fix; the system's internal ability to maintain itself atrophies over time. | An external balancing loop resolves symptoms quickly, starving and eroding the slow internal balancing loop. | The system becomes completely dependent on the external intervenor; collapse occurs if intervenor leaves. | Target the root cause; gradually withdraw the external intervention while rebuilding native capacity. |
| **Rule beating** | Rules are strictly followed to the letter, but the intended outcome is systematically undermined. | Balancing loop established by authority produces perverse reinforcing feedback through loophole exploitation. | Management responds with more rigid micromanagement rules, generating even more perverse evasion. | Rewrite rules to align incentives with actual intent; reward spirit over compliance checkboxes. |
| **Seeking the wrong goal** | System hits all specified key performance indicators, yet the organization or environment fails. | Balancing loop rigorously forces system state toward an inaccurate proxy metric. | Conflating the proxy indicator with system purpose (Goodhart's Law / Campbell's Law). | Audit metrics against fundamental purpose; discard metrics that distort functional health. |

## Numerical thresholds and heuristics

- **Delay-to-response stability ratio**:
  - Let $\tau$ be the total feedback loop delay (perception + decision + execution).
  - Let $T_r$ be the system response time (time required for flow to adjust the stock by 50%).
  - If $\tau < 0.2 \cdot T_r$: System is stable with minimal overshoot.
  - If $0.2 \cdot T_r \le \tau \le 0.8 \cdot T_r$: Damped oscillation occurs (transient ringing).
  - If $\tau > 0.8 \cdot T_r$: Sustained oscillation or catastrophic overshoot and collapse occurs.
- **Buffer capacity sizing**:
  - Minimum buffer size must equal $3 \cdot \sigma_{\text{inflow}} \cdot \tau_{\text{outflow}}$, where $\sigma$ is inflow variance and $\tau$ is outflow adjustment delay.
  - Sizing buffers beyond $10 \times$ average flow cycle introduces unacceptable system sluggishness.
- **Reinforcing doubling time**:
  - Doubling time $T_d \approx 70 / r$, where $r$ is percentage growth rate per period.
  - When $T_d$ is shorter than the shortest balancing loop delay $\tau$, exponential runaway is guaranteed.
- **Information visibility latency**:
  - Decision-makers must receive stock telemetry within $0.1 \times$ the stock turnover time ($T_{\text{turnover}} = \text{Stock} / \text{Outflow}$).

## Warning signs and tells

- **The blame tell**: Participants attribute systemic failure to incompetent personnel, bad weather, or malicious rivals instead of boundary structures.
- **The push-harder tell**: Management responds to policy failure by increasing funding, staffing, or penalties along existing parameter dials (#12).
- **The phantom metric tell**: Dashboards show 100% green operational status while core asset stocks are degrading.
- **The unmetered sink tell**: System accounting monitors resource consumption carefully but ignores the accumulation of waste or toxic exhaust.
- **The emergency crutch tell**: A temporary workaround, manual script, or external consulting engagement remains active after 6 months.
