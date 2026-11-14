---
name: meadows-systems-dynamics
description: "Systems dynamics, feedback loops, stock-and-flow accounting, and systemic leverage points via Donella Meadows' 'Thinking in Systems'. Explicit-only; invoke with /meadows-systems-dynamics <topic>."
disable-model-invocation: true
provenance:
  mode: research-synthesis
  source: "Thinking in Systems: A Primer (Meadows, 2008)"
  grounded: false
---

<!--
Mode A (Grounded Ingestion) for Meadows (1999), "Leverage Points: Places to Intervene in a
System" -- staged via extract_media.py; all 12 leverage points verified verbatim. See sources.md.
Mode B (Research Synthesis) for the remainder: "Thinking in Systems: A Primer" (2008) is a
commercial monograph, NOT ingested. Stock-and-flow accounting and the archetype matrix trace
to it and are not page-indexed.
Promoted to plugins/vault/skills/meadows-systems-dynamics.
-->

# Thinking in systems: system dynamics and leverage points

**Author**: Donella H. Meadows | **Mode**: Research Synthesis | **Status**: Promoted (plugins/vault)

An operational toolkit for modeling complex feedback systems, diagnosing structural failure modes, auditing stocks and flows, and intervening at high-leverage control points.

## Fast decision router

| When facing... | Consult | Key rule / invariant |
|---|---|---|
| Queue bloat, resource drain, or buffer exhaustion | [cheatsheet.md](cheatsheet.md) | Stocks change only through flows over time. You cannot change a stock instantly. |
| Cyclical surging, inventory whip, or setpoint hunting | [patterns.md](patterns.md) | Oscillations come from delays in balancing loops. Shorten information lags or reduce gain. |
| Perverse compliance, cheating, or metric evasion | [references/ch03-system-archetypes-traps.md](references/ch03-system-archetypes-traps.md) | Rule beating: redesign rules around actual intent rather than auditing compliance metrics. |
| Repeated parameter tweaks producing zero lasting change | [references/ch04-twelve-leverage-points.md](references/ch04-twelve-leverage-points.md) | Parameter tweaks (#12) are lowest leverage. Move to information links (#6) and rules (#5). |
| Shared resource depletion or tragedy of the commons | [patterns.md](patterns.md) | Exhortation never protects a commons. Privatize boundaries or enforce mutual governance. |
| Chronic dependency on external consultants or tools | [references/ch03-system-archetypes-traps.md](references/ch03-system-archetypes-traps.md) | Shifting the burden: external intervenors atrophy endogenous capability. Phase out intervention. |
| Long-term governance, resilience, or boundary design | [references/ch05-living-in-a-world-of-systems.md](references/ch05-living-in-a-world-of-systems.md) | Efficiency destroys resilience when slack buffers are removed. Keep feedback links local. |

## Core mental models

- **Stocks vs flows**: A stock is an accumulation of physical material or information built up over time. A flow is the rate of change per unit time that adds to or drains from the stock. Stocks have inertia, act as buffers, and decouple inflows from outflows.
- **Feedback delays**: A delay is the elapsed time between a change in a stock and the system's corrective response. Delays in balancing loops inevitably generate oscillations, hunting, or overshoot when response gain is high.
- **12 leverage points hierarchy**: Points of intervention are ranked from weakest (#12 parameters, numbers, constants) to strongest (#1 transcending paradigms). High leverage alters information flows (#6), rules (#5), self-organization (#4), and system goals (#3).
- **System archetypes**: Common systemic traps (Policy Resistance, Tragedy of the Commons, Drift to Low Performance, Escalation, Success to the Successful, Shifting the Burden, Rule Beating, Wrong Goal) arise from structure, not individual malice. Fix the structure, not the people.
- **The non-linearity invariant**: System relationships are rarely linear. Doubling an inflow does not guarantee a doubling of the stock, because feedback loops activate non-linear thresholds and limiting factors (Liebig's Law).

## Chapter index

| # | Chapter | Key frameworks |
|---|---|---|
| ch01 | [ch01-basics-stocks-flows.md](references/ch01-basics-stocks-flows.md) | Bathtub model, stock-flow accounting, dynamic equilibrium, buffer delays |
| ch02 | [ch02-feedback-loops-delays.md](references/ch02-feedback-loops-delays.md) | Balancing loops, reinforcing loops, information and delivery delays, systems zoo |
| ch03 | [ch03-system-archetypes-traps.md](references/ch03-system-archetypes-traps.md) | 8 systemic traps, bounded rationality, burden shifting, rule beating |
| ch04 | [ch04-twelve-leverage-points.md](references/ch04-twelve-leverage-points.md) | 12 leverage points hierarchy (#12 parameters to #1 paradigms) |
| ch05 | [ch05-living-in-a-world-of-systems.md](references/ch05-living-in-a-world-of-systems.md) | Systems wisdom, resilience vs efficiency, self-organization, intrinsic responsibility |

## Supporting documents

- [cheatsheet.md](cheatsheet.md): Fast judgment rules, 12 leverage points table, archetypes matrix, and numerical heuristics.
- [patterns.md](patterns.md): Concrete protocols for stock audits, oscillation damping, high-leverage intervention, and archetype remediation.
- [glossary.md](glossary.md): Canonical definitions of system dynamics terms.
- [references/](references/): Five comprehensive chapter deep-dives.
