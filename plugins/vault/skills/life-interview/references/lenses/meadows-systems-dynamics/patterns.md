# Patterns and protocols: systems dynamics

Operational recipes for auditing stocks, damping feedback oscillations, executing high-leverage interventions, and remediating system archetypes from Donella Meadows (2008).

## Pattern 1: Stock-flow boundary audit

Identify hidden inflows, unmetered outflows, boundary leakages, and buffer capacities in a failing or unmonitored subsystem.

### Trigger
A system experiences unexplained asset depletion, queue buildup, memory bloating, cache exhaustion, or financial bleed despite all logged flows appearing normal.

### Mechanics and procedure
1. **Define the stock boundary**: Name the physical or informational accumulation. The stock must be measurable at any instantaneous freeze-frame (e.g. Megabytes in cache, pending tickets in backlog, dollars in treasury, active connections).
2. **Catalog all physical inflows**: Trace every upstream source that adds to the stock. Quantify the inflow rate per unit of time ($d S_{\text{in}} / dt$).
3. **Catalog all physical outflows**: Trace every downstream destination that depletes the stock. Quantify the outflow rate per unit of time ($d S_{\text{out}} / dt$).
4. **Audit unmetered leakages**: Check for unlogged outflows:
   - Evaporation, abandonment, or unhandled timeouts.
   - Externalized waste, background degradation, or undocumented cron tasks.
5. **Establish dynamic equilibrium conditions**: Compare total inflow $\sum F_{\text{in}}$ to total outflow $\sum F_{\text{out}}$. If $\sum F_{\text{in}} \ne \sum F_{\text{out}}$, calculate the rate of accumulation or depletion.
6. **Verify buffer bounds**: Measure the maximum capacity $S_{\max}$ and minimum operational threshold $S_{\min}$. Calculate the run-out time $T_{\text{exhaust}} = S(t) / (\sum F_{\text{out}} - \sum F_{\text{in}})$ when outflows dominate.

### Trade-offs
- Setting wide boundaries captures all externalities and hidden sinks but increases monitoring overhead and slows down analysis.
- Setting narrow boundaries simplifies modeling but blinds the system to upstream resource exhaustion and downstream environmental toxicity.

### Failure modes
- **Confusing a flow with a stock**: Attempting to manage a rate directly without measuring the reservoir, or treating an accumulated stock as a transient rate.
- **Assuming instant adjustment**: Believing that throttling an inflow instantly drops the stock, forgetting that a stock drains only as fast as its physical outflow rate permits.

---

## Pattern 2: Delay diagnostic and oscillation damping

Detect and decompose feedback delays, eliminate phase-lag hunting, and dampen cyclical overshoots in balancing control loops.

### Trigger
A system displays cyclical surging, boom-and-bust hiring, inventory whiplash, alternating server throttling and saturation, or oscillating temperature and pricing.

### Mechanics and procedure
1. **Trace the balancing loop chain**: Map the path from stock measurement to sensor, decision engine, actuator, and physical flow.
2. **Decompose the loop delay into three distinct stages**:
   - *Perception delay ($\tau_p$)*: Time from physical stock change to sensor registration and ingestion into telemetry.
   - *Decision delay ($\tau_d$)*: Time from telemetry receipt to evaluation, policy execution, and command generation.
   - *Delivery delay ($\tau_x$)*: Time from actuator command dispatch until the physical flow modifies the target stock.
   - Compute total loop delay: $\tau_{\text{total}} = \tau_p + \tau_d + \tau_x$.
3. **Calculate controller gain**: Determine how aggressively the actuator adjusts flow per unit of error between actual stock $S$ and desired stock $S^*$:
   $$\Delta F = K \cdot (S^* - S)$$
4. **Evaluate stability criterion**:
   - Compare $\tau_{\text{total}}$ to system response time $T_r$ (the time required for flow change $\Delta F$ to close half the stock gap).
   - If $\tau_{\text{total}} > 0.5 \cdot T_r$, the system is in an under-damped or unstable hunting regime.
5. **Execute the damping sequence**:
   - *Phase 1 (Immediate)*: Halve the controller gain $K$. Reduce the magnitude of corrective orders to eliminate overshoot.
   - *Phase 2 (Information)*: Shorten $\tau_p$ and $\tau_d$ by introducing streaming telemetry, removing batch aggregation intervals, and automating approval steps.
   - *Phase 3 (Physical)*: If delivery delay $\tau_x$ is physically immutable (e.g. shipping time, hardware fabrication, human training), introduce pipeline visibility. Factor items already in flight into the ordering equation:
     $$\Delta F = K \cdot (S^* - S - \text{InFlight})$$

### Trade-offs
- Low controller gain stops oscillation and overshoot, but increases the time required to reach steady-state target.
- High gain reaches target rapidly, but triggers violent oscillation and risks physical collapse if unexpected shocks arrive.

### Failure modes
- **Speeding up actuator power while delays remain long**: Increasing flow capacity without fixing measurement lag causes faster, larger, and more destructive overshoots.
- **Ignoring pipeline inventory**: Ordering new stock based purely on local deficit without accounting for orders already dispatched, generating the classic bullwhip effect.

---

## Pattern 3: High-leverage intervention protocol

Climb Meadows' hierarchy of leverage points to solve persistent problems that resist repeated parameter tuning.

### Trigger
An engineering team, product organization, or operational pipeline continues to fail or produce pathological behavior after multiple rounds of budget increases, quota changes, penalty increases, or staffing adjustments.

### Mechanics and procedure
1. **Catalog historical interventions**: List every fix attempted over the past 12 to 24 months. Categorize each against Meadows' leverage scale:
   - Tier C (Weak): #12 Parameters, #11 Buffers, #10 Physical structures.
   - Tier B (Medium): #9 Delays, #8 Balancing loops, #7 Reinforcing loops.
   - Tier A (Strong): #6 Information flows, #5 Rules, #4 Self-organization, #3 Goals, #2 Paradigms.
2. **Identify the compensating balancing loop**: Find the internal negative feedback mechanism that cancels out parameter tweaks. (For example, hiring more engineers increases communication overhead, canceling out the added coding capacity).
3. **Design an information flow intervention (#6)**:
   - Identify who makes critical decisions without seeing downstream costs.
   - Deliver missing feedback signals directly to the point of decision.
   - Example: Expose compute costs directly on developer pull request screens instead of routing monthly cloud bills to finance.
4. **Redesign the rules of the system (#5)**:
   - Alter the operational incentives, constraints, or permission boundaries.
   - Example: Require feature developers to carry the pager for their own services, instantly coupling deployment speed with operational reliability.
5. **Reframe the system goal (#3)**:
   - Determine whether the official objective function rewards an unintended side-effect.
   - Replace proxy metrics with indicators of systemic durability and holistic health.
6. **Deploy at Tier B or A and observe for 2 system response cycles**: Measure stock levels without applying further parameter pressure.

### Trade-offs
- Tier A interventions require organizational authority, challenge entrenched mental models, and create short-term friction during transition.
- Tier C interventions are politically frictionless to approve, but burn resources and leave the root pathology untouched.

### Failure modes
- **Pushing high leverage in the wrong direction**: Using high-leverage points (like rewriting rules or redefining goals) without understanding existing feedback loops can destabilize a functional system.
- **Premature paradigm warfare**: Attacking cultural mindsets (#2) through argument before providing an operational demonstration through information flows (#6) and revised rules (#5).

---

## Pattern 4: Archetype remediation playbook

Diagnose and dismantle systemic traps, including addiction/burden-shifting loops, tragedy of the commons, and escalation dynamics.

### Trigger
A system exhibits recognized pathological dynamics: an open commons is deteriorating, an external patch has become a permanent crutch, or two competing subsystems are locked in an arms race.

### Mechanics and procedure

#### Scenario A: Remediating shifting the burden (Addiction)
1. **Identify the symptoms and the crutch**: Map the quick fix (external balancing loop) and the fundamental solution (internal balancing loop).
2. **Assess endogenous capacity**: Measure the degraded internal mechanism. Determine how far native self-regulation has atrophied.
3. **Design a phased withdrawal schedule**:
   - Establish a committed timeline for scaling down external intervention (e.g. reduce consultant presence by 25% per month).
   - Direct resources toward rebuilding indigenous capacity before the external crutch is completely removed.
4. **Re-engage native feedback**: Reinstate direct consequences on the primary subsystem so local actors feel pressure to maintain health.

#### Scenario B: Remediating tragedy of the commons
1. **Measure regeneration and carrying capacity**: Determine the maximum sustainable yield or throughput of the shared stock.
2. **Select governance architecture**:
   - *Option 1 (Privatization)*: Divide the commons into discrete parcels with private boundaries, so each user bears the direct cost of over-exploitation.
   - *Option 2 (Mutual coercion mutually agreed upon)*: Keep the commons collective, but create a governing body that meters access, sets hard quotas, and applies penalties for infractions.
3. **Deploy transparent telemetry**: Make individual resource extraction visible to all participants in real time.
4. **Enforce graduated sanctions**: Apply low-friction warnings for minor over-use, escalating to total access revocation for repeated boundary violations.

#### Scenario C: Remediating escalation
1. **Map the relative setpoints**: Identify how Actor A's defense is interpreted as Actor B's threat.
2. **Introduce an asymmetric dampener**:
   - Negotiate a binding mutual ceiling on the competitive stock (e.g. advertising spending limits, code freeze agreements).
   - Or execute a verifiable unilateral concession that reduces threat perception without compromising vital security buffers.
3. **Shift to a cooperative game structure**: Rewire incentives so both actors share in a larger joint stock rather than fighting over a fixed pool.

### Trade-offs
- Rebuilding atrophied native capacity causes a transient drop in short-term performance while the crutch is removed.
- Governing a commons requires continuous administrative overhead and monitoring infrastructure.

### Failure modes
- **Cold turkey withdrawal without capacity rebuilding**: Cutting off an external intervenor before native capacity is repaired causes catastrophic system failure.
- **Relying on moral appeals for commons preservation**: Asking users to voluntarily restrain extraction while defectors extract without penalty guarantees commons collapse.
