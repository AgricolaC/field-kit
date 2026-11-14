# Chapter 2: Feedback loops and delays: a visit to the systems zoo

## Core idea
Feedback loops are closed chains of causal connections that govern flow rates based on current stock levels. Reinforcing loops drive exponential growth or collapse, while balancing loops maintain stability but produce cyclical oscillations when delayed.

## Frameworks introduced

### The feedback loop dichotomy
Every dynamic behavior in the universe is produced by combinations of two feedback mechanisms:
- **Balancing loops (negative feedback)**: Stabilizing, goal-seeking loops that resist change. They measure the gap between actual stock level and a target setpoint, adjusting flows to eliminate the discrepancy.
- **Reinforcing loops (positive feedback)**: Self-amplifying loops that compound change in the same direction. An increase in the stock increases the inflow, which increases the stock further, generating exponential growth, vicious cycles, or runaway collapse.

### Loop dominance
In systems containing multiple competing loops, one loop dominates system behavior at any given time:
- When a reinforcing loop dominates, the system exhibits exponential takeoff or rapid spiral.
- When a balancing loop gains dominance, growth decelerates, curves toward an asymptote, or levels off into dynamic equilibrium.
- Shifts in loop dominance occur when non-linear thresholds or capacity constraints are crossed.

### The delay taxonomy
Delays are unavoidable in physical and organizational systems. They occur in three sequential stages:
1. **Perception delay**: Time between a physical change in the stock and its detection by sensors or human observers.
2. **Decision delay**: Time between receiving information and deciding on an operational response.
3. **Delivery (execution) delay**: Time between issuing a corrective command and the physical arrival or completion of the flow.

### The oscillation zoo
When a balancing loop operates with time delays and high corrective gain, it inevitably generates oscillatory behavior:
- **Damped oscillation**: The system swings above and below target, with each cycle smaller than the last, eventually settling on the setpoint. Occurs when total delay is small relative to response time.
- **Sustained oscillation**: The system swings continuously in a perpetual cycle of overshooting and undershooting. Occurs when delay is approximately equal to corrective response time.
- **Overshoot and collapse**: The system overshoots carrying capacity so violently that it degrades the resource base, permanently shrinking the system's future capacity.

## Key concepts

- **Information link**: A connection that conveys the state of a stock to a flow controller without moving physical mass.
- **Set point**: The desired target level of a stock in a balancing feedback loop.
- **Carrying capacity**: The maximum population or load that an environment can sustain indefinitely without degrading the capital stock of resources.
- **Phase shift**: The temporal offset between the measurement of an error and the delivery of corrective flow, turning corrective actions into destructive destabilizers.

## Anti-patterns

- **Pushing on the gas in a turn**: Applying additional corrective force when an actuator delay hides progress. For example, turning up the thermostat to maximum because a cold room does not heat up within two minutes.
- **Ignoring pipeline inventory**: Ordering new supplies based only on shelf deficits while ignoring orders already placed and in transit. This induces the classic bullwhip effect.
- **Linear extrapolation in exponential regimes**: Projecting compounding growth or disease spread as a straight line, which drastically underestimates near-term risk and delays critical intervention.

## Worked example / scenario

### The supply chain bullwhip oscillation
A retail supply chain experiences severe inventory whipping and factory closures following a minor shift in consumer buying behavior.

#### 1. System structure
- **Stocks**: Retailer Shelf Stock ($S_r$), Wholesaler Warehouse Stock ($S_w$), Factory Warehouse Stock ($S_f$).
- **Flows**: Consumer Purchases, Retailer Restock Orders, Factory Production Orders, Factory Assembly Output.
- **Delays**:
  - Retailer sales review delay: 1 week (perception delay).
  - Wholesaler order processing delay: 1 week (decision delay).
  - Factory manufacturing and shipping lead time: 3 weeks (delivery delay).
  - Total loop pipeline delay: 5 weeks.

#### 2. The perturbation
Consumer purchases step up abruptly by 20%, rising from 100 units/week to 120 units/week, and remain steady at 120 units/week.

#### 3. The pathological cycle
- **Week 1**: Retailer shelf drops by 20 units. Retailer sees stock deficit after 1 week.
- **Week 2**: To rebuild buffer stock and cover the higher sales rate, retailer orders 150 units from wholesaler.
- **Week 3**: Wholesaler receives the 150-unit order. Wholesaler inventory drops sharply. To catch up, wholesaler orders 200 units from the factory.
- **Week 4**: Factory receives order for 200 units. Factory schedules overtime, expanding production capacity to 240 units/week.
- **Weeks 5 to 7**: Factory churns out 240 units/week. Products travel down the shipping pipeline.
- **Week 8**: The pipeline empties at the retail level. Retailer receives 150 units while demand is only 120, filling shelves to overflowing. Retailer cancels all new orders.
- **Week 9**: Wholesaler receives 200 units from factory while retailer orders 0. Wholesaler warehouses exceed maximum capacity. Wholesaler cancels all factory orders.
- **Week 10**: Factory has expanded production lines to 240 units/week, but receives zero orders. Factory warehouses overflow. Factory halts assembly lines, fires contract staff, and incurs massive financial losses.

#### 4. The structural remediation
1. **Share point-of-sale data instantly**: The factory and wholesaler connect directly to retail checkout telemetry, eliminating the 2-week perception and processing delay.
2. **Include orders in flight in order formulas**: Every actor modifies their ordering equation to subtract pipeline inventory:
   $$\text{Order} = \text{Forecasted Sales} + K \cdot (\text{Target Stock} - \text{Actual Stock} - \text{InFlight})$$
3. **Dampen actuator gain ($K$)**: Retailers smooth weekly ordering variance rather than attempting to restore full inventory buffers in a single cycle.

## Key takeaways
1. Exponential behavior is always driven by a reinforcing feedback loop. It continues until a balancing loop or resource boundary halts it.
2. Delays in balancing loops turn corrective intent into oscillatory overshooting. High controller gain amplifies the amplitude of the swings.
3. System stability is achieved by shortening information delays or lowering response gain, not by increasing actuator power.

## Connects to
- [ch01-basics-stocks-flows.md](ch01-basics-stocks-flows.md): The physical stocks and flows modulated by feedback loops.
- [ch03-system-archetypes-traps.md](ch03-system-archetypes-traps.md): Pathological feedback architectures and behavioral traps.
- [patterns.md](../patterns.md): Pattern 2 (Delay Diagnostic and Oscillation Damping).
