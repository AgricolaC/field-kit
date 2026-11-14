# Glossary: systems dynamics

Canonical definitions of core concepts from Donella H. Meadows' "Thinking in Systems: A Primer" (2008), arranged alphabetically.

### Balancing loop
A stabilizing, goal-seeking, negative feedback loop that opposes directional change in a stock. When the stock moves away from a target setpoint, a balancing loop adjusts inflows or outflows to return the stock to that setpoint.
- *Mathematical characterization*: Negative sign on the closed-loop transfer function ($d(\Delta S) / dt = -k \cdot \Delta S$).
- *Operational example*: A home thermostat that activates furnace heat when room temperature drops below target, or a cloud autoscaler that terminates excess instances when CPU load falls below threshold.
- *Failure mode*: If delays exist within the loop, the balancing loop produces oscillations or hunting instead of stability.

### Bounded rationality
The condition in which human or automated actors make reasonable, logical decisions based on the partial, localized information they possess, yet produce catastrophic or sub-optimal system-wide outcomes because nobody sees the entire system.
- *Operational formulation*: Local optimization under incomplete information generates global dysfunction.
- *Operational example*: Individual store managers ordering extra inventory during a perceived shortage, collectively causing warehouse stockouts and subsequent oversupply whiplash (the bullwhip effect).
- *Failure mode*: Blaming participants for malice or incompetence instead of redesigning the information architecture to widen the actors' horizons.

### Dynamic equilibrium
A steady state in which the level of a stock remains constant over time because the sum of all inflow rates precisely equals the sum of all outflow rates, even though continuous physical throughput occurs.
- *Mathematical characterization*: $d S / dt = \sum \text{Inflow} - \sum \text{Outflow} = 0$, where $\sum \text{Inflow} > 0$.
- *Operational example*: A reservoir maintaining a steady water elevation while water continuously enters from a river and exits through hydroelectric turbines at the exact same volumetric rate.
- *Failure mode*: Mistaking dynamic equilibrium for a static, inert state and underestimating the energy or flow capacity required to maintain it.

### Flow
The rate at which physical material, energy, or information is added to or subtracted from a stock over a defined unit of time. Flows represent movement, activity, and instantaneous rate of change.
- *Mathematical characterization*: $F(t) = d S(t) / dt$. Units are always [Stock units] / [Time unit] (e.g. liters per second, commits per week, dollars per month).
- *Operational example*: Server request ingestion rate (requests per second), network packet transmission speed (Megabits per second), or developer hiring rate (engineers per quarter).
- *Failure mode*: Attempting to change a stock without altering its flows, or managing flows without tracking the reservoir they feed.

### Information link
A connection that transmits knowledge of a stock's current state to an actor or automated controller that governs a flow. Information links consume negligible physical energy compared to the flows they modulate, making them high-leverage intervention targets.
- *Operational formulation*: A feedback signal path that couples state observation to actuator decision logic.
- *Operational example*: Displaying real-time electricity consumption and dollar cost on a hallway monitor inside a house, which prompts occupants to turn off unused appliances.
- *Failure mode*: Information links are easily severed, delayed, corrupted, or delayed by bureaucratic silos, blinding controllers to the physical state of the system.

### Leverage point
A place in a system's structure where a small shift in one element produces large, enduring changes in system-wide behavior. Meadows identified 12 distinct leverage points, showing that leverage increases as one moves from parameters to feedback loops, rules, and system goals.
- *Operational formulation*: The gradient of systemic behavioral shift relative to intervention effort: $\partial (\text{System State}) / \partial (\text{Intervention})$.
- *Operational example*: Instead of hiring inspectors to verify industrial effluent safety (#12 parameter), requiring factories to place their water intake pipes immediately downstream from their own waste discharge pipes (#6 information flow).
- *Failure mode*: Pushing leverage points in the wrong direction, or obsessing over parameter adjustments while leaving defective loop structures intact.

### Limiting factor
An essential input, nutrient, or resource whose scarcity sets the upper bound on the growth or throughput of a reinforcing loop, in accordance with Liebig's Law of the Minimum.
- *Operational formulation*: System throughput is bounded by $\min(R_1, R_2, \dots, R_n)$, where $R_i$ represents the availability of resource $i$.
- *Operational example*: Adding more CPU cores to a web application server yields zero throughput improvement when the database connection pool is fully exhausted.
- *Failure mode*: Continuing to pump abundant resources into a stagnant system while ignoring the single binding constraint that halts progress.

### Non-linearity
A relationship between system variables where cause and effect are not proportional. In non-linear systems, a tiny input change can trigger a disproportionate collapse, or a large input push can produce zero observable output change due to threshold effects.
- *Mathematical characterization*: $f(a \cdot x + b \cdot y) \ne a \cdot f(x) + b \cdot f(y)$.
- *Operational example*: Pavement friction drops abruptly rather than gradually once road ice reaches a critical thickness, causing vehicular skids.
- *Failure mode*: Using linear extrapolation to project future behavior in systems governed by feedback loops with capacity ceilings.

### Oscillation
A repeating cyclical fluctuation of a stock above and below a target setpoint, caused by time delays in a balancing feedback loop combined with aggressive corrective action.
- *Operational formulation*: Phase shift in feedback signals resulting in overshoot, delayed reversal, undershoot, and cyclic hunting.
- *Operational example*: The two-year boom-and-bust cycle of tech hiring, where companies over-hire during peak demand, institute hiring freezes when profits dip, and experience talent shortages when market demand returns.
- *Failure mode*: Attempting to correct an oscillation by applying larger, faster interventions, which amplifies cycle amplitude and risks catastrophic collapse.

### Reinforcing loop
A self-amplifying, positive feedback loop where an initial change in a stock generates a flow that further compounds that change in the same direction, leading to exponential growth, vicious spirals, or collapse.
- *Mathematical characterization*: Positive sign on the closed-loop transfer function ($d S / dt = r \cdot S(t)$, yielding $S(t) = S_0 \cdot e^{r t}$).
- *Operational example*: Compound interest in a savings account, virality in social network adoption, or an escalating server crash loop where crashing instances increase the traffic burden on surviving instances.
- *Failure mode*: Assuming a reinforcing loop can expand indefinitely without hitting an unavoidable physical limiting factor.

### Resilience
The capacity of a system to survive, adapt, self-repair, and maintain its core function in the presence of unexpected shocks, disturbances, and environmental turbulence.
- *Operational formulation*: The range of perturbation a system can absorb before losing its stabilizing balancing feedback loops.
- *Operational example*: A distributed microservice cluster designed with graceful degradation, fallback caches, multi-region failover, and rate-limiting circuit breakers.
- *Failure mode*: Stripping away redundancy and buffer capacity in pursuit of short-term cost efficiency, leaving the system brittle and susceptible to single-point failure.

### Self-organization
The ability of a complex system to evolve, learn, generate new structures, diversify its internal subsystems, and create novel rules without centralized direction or command.
- *Operational formulation*: Emergent structural complexity arising from simple local rules and evolutionary mutation.
- *Operational example*: The development of open-source software ecosystems like the Linux kernel, where thousands of independent contributors organize complex operating systems through distributed version control.
- *Failure mode*: Enforcing rigid top-down operational standardization that suppresses local experimentation and extinguishes adaptive self-organization.

### Stock
An accumulation of physical material, energy, or information that has built up over time and acts as the memory of past flows in the system. A stock can be measured at any single point in time.
- *Mathematical characterization*: $S(t) = S(t_0) + \int_{t_0}^t (\text{Inflow}(s) - \text{Outflow}(s)) \, ds$. Units are pure quantities (e.g. liters, lines of code, dollars, users).
- *Operational example*: Total cash balance in bank accounts, backlog items in an issue tracker, accumulated technical debt in a codebase, or stored carbon in forest biomass.
- *Failure mode*: Attempting to drain or fill a stock instantaneously without allocating sufficient time for flow rates to integrate over the interval.

### Subsystem
A bounded component within a larger hierarchical system that performs a distinct, localized function while interacting with other components through defined interfaces and feedback channels.
- *Operational formulation*: A modular feedback network with high internal coupling and lower external coupling.
- *Operational example*: The billing subsystem within an enterprise e-commerce platform, which manages user credit balances while communicating with the inventory and shipping subsystems via messaging queues.
- *Failure mode*: Sub-optimization, where an individual subsystem optimizes its own local metric at the direct expense of the overall system's health.

### System archetype
A recurring structural pattern of stocks, flows, and feedback loops that produces a characteristic, predictable behavioral pathology across diverse physical, biological, social, and technical domains.
- *Operational formulation*: A template feedback topology that generates identifiable failure modes regardless of domain context.
- *Operational example*: The "Shifting the Burden" archetype appearing identically in human substance addiction, crop pesticide dependence, and server restart automation.
- *Failure mode*: Treating each occurrence of an archetype as a novel, isolated crisis rather than applying established structural remedies.
