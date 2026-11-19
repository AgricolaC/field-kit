---
name: simpy
description: "Process-based discrete-event simulation in Python. Use for modeling queues, shared resources (Resource, PriorityResource, PreemptiveResource, Container, Store), latency, capacity planning, and operational workflows. Run Monte Carlo replications with explicit PRNG seeds, compute confidence intervals with transient warm-up removal, and log event traces."
disable-model-invocation: true
---

# SimPy

Process-based discrete-event simulation framework for queuing networks, capacity planning, logistics, and resource contention modeling with rigorous statistical replication.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Explicit Seed & Independent Streams**: Single runs are never proof of system stability. Run $N \ge 30$ replications with independent PRNG seeds (`random.Random(seed)`).
2. **Warm-Up Period Removal**: Identify initial transient phase using Welch's moving average method before collecting steady-state statistics (queue length, wait times).
3. **Resource Semantic Rigor**: Select resource types strictly: `Resource` (FIFO/capacity), `PriorityResource` (priority sorting), `PreemptiveResource` (preemptive interruption), `Container` (continuous levels), `Store` (discrete item routing).
4. **Finite Horizon & Deadlock Guards**: Always specify `env.run(until=sim_time)` and monitor queues for unbounded memory leaks.

---

## Bundled CLI Tool Suite (`scripts/`; run from your project directory)

| Stage | Command | Action |
|---|---|---|
| **Validate Config** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/simpy/scripts/validate_simulation_config.py" config.json` | Validates event distribution, resources, and horizon |
| **Run Replications**| `python3 "${CLAUDE_PLUGIN_ROOT}/skills/simpy/scripts/replication_runner.py" --config experiment.json --output intervals.json` | Executes independent replications and computes 95% CIs |
| **Queue Scenario** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/simpy/scripts/bounded_queue_scenario.py" --config queue.json --output scenario.json` | Runs bounded-buffer M/M/c/k queuing model |
| **Trace Summary** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/simpy/scripts/event_trace_summary.py" trace.jsonl` | Aggregates event wait times, bottlenecks, and utilization |
| **Resource Monitor**| `python3 "${CLAUDE_PLUGIN_ROOT}/skills/simpy/scripts/resource_monitor.py" --samples resource.csv --output monitor.json` | Computes time-weighted queue length and server utilization |
| **Template Gen** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/simpy/scripts/basic_simulation_template.py" --config queue.json --output run.json` | Runs finite-horizon queue template and emits JSON report |

---

## Reference Guides

- [`references/simulation-methodology.md`](references/simulation-methodology.md) — Monte Carlo replications, warm-up identification, variance reduction.
- [`references/resources.md`](references/resources.md) — Resource, PriorityResource, PreemptiveResource, Container, Store semantics.
- [`references/events.md`](references/events.md) — Timeouts, events, conditions (`AnyOf`, `AllOf`), callbacks, and interruption.
- [`references/process-interaction.md`](references/process-interaction.md) — Process chaining, inter-process signaling, and interruption handling.
- [`references/monitoring.md`](references/monitoring.md) — Time-weighted averages, queue sampling, Little's Law verification.
- [`references/real-time.md`](references/real-time.md) — RealtimeEnvironment for hardware-in-the-loop and wall-clock synchronization.
- [`references/cli-guide.md`](references/cli-guide.md) — Detailed arguments and input schemas for the bundled CLI tools.
- [`references/sources.md`](references/sources.md) — Queuing theory, discrete event literature, and benchmark citations.

---

## Vault Integration

Downstream throughput metrics, bottleneck analyses, and queuing parameters feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
