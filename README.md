# field-kit

The private companion for every repository on this machine.

field-kit provides a zero-bloat agent cognition substrate, fail-closed safety guards, red-green TDD discipline, and modular domain suites across multiple agent harnesses. It is installed once locally, operates globally across all projects, and seamlessly integrates with the Obsidian Vault for lifelong personal tracking and concept synthesis.

## Harnesses

field-kit runs across two active harnesses from one clone:

- **Claude Code**: Loads the local marketplace plugins in `plugins/<name>` and the global rules from `~/.claude/CLAUDE.md`.
- **Google Antigravity** (including T3 Code Antigravity homes): Loads field-kit as a global plugin in `~/.gemini/config/plugins/field-kit` (and `<T3 Antigravity home>/config/plugins/field-kit`), with global rules and `hooks.json` at the plugin root; agents read skills by path.
- **Codex** (frozen): Not maintained (`bin/setup-codex` remains for reference; `bin/check-agent-rules` flags it for removal once `~/.codex/sessions` has no session newer than 30 days).

`bin/setup-global` links the global rules and Antigravity plugin from the main clone. Both active harnesses share the machine-wide fail-closed command guard (`plugins/core/hooks/deny-dangerous.sh`) and sub-agent plan gate (`plugins/core/hooks/ask-subagent.sh`).

## Capability Domains (10 Active Plugins)

Skills compete for model attention on every turn. To preserve the context window, field-kit uses adaptive routing ([ADR-0026](docs/adr/0026-adaptive-capability-routing.md)), explicit-only invocation (`disable-model-invocation: true`), progressive-disclosure hub skills (`SKILL.md` <= 150 lines + `references/` + `scripts/`), and top-level domain suites grouped into four clusters:

1. **Engineering Substrate**:
   - `core` (ON): Universal cognition substrate, `core:flow` adaptive router, planning, and safety hooks.
   - `craft` (ON): Software engineering playbooks (red-green TDD, deep module design, code review, bug-fixing).
   - `factory` (ON): Project values interview and standalone repository stamping.
   - `meta` (ON): Agent skill authoring, harness auditing, and zero-dependency mechanism harvesting (`meta:cannibalize`).

2. **Production Craft**:
   - `web` (ON): Live-docs-first web architecture invariant hub (framework/package version lookup + security, payments, and boundaries).
   - `design` (ON): Visual design craft (`design` hub + 5 lenses including presentations) and technical/WCAG/performance/SEO auditing (`audit`).
   - `studio` (ON): Deferred creative direction hub (`director`) and motion-video production (`openfilm`).

3. **Research & Computation**:
   - `research` (ON): Six workflow-staged research hubs (`paper-lookup`, `peer-review`, `literature-review`, `quant`, `publish`, `timesfm`).
   - `science-sim` (ON): Deferred domain simulation engines (`cantera`, `fluidsim`, `networkx`, `pennylane`, `pybamm`, `qiskit`, `simpy`, `what-if-oracle`).

4. **Personal Knowledge**:
   - `vault` (ON): Four deferred Obsidian knowledge hubs (`life-interview`, `learn`, `ingest`, `ops`) backed by local MCP and deterministic scripts.

*New third-party intake stages in `plugins/shelf` (off by default; zero attention cost). Retired plugins (`mobile`, `seo`, `science-data`, `science-math`, `science-viz`) remain archived at git tag `pre-minimalism-2026-11`.*

## Personal & Project Seam

- **The Vault is the Personal Companion**: Overarching life pursuits, lifelong learning, and cross-project knowledge synthesis route directly to the Obsidian Vault at `~/Documents/Obsidian Vault` (`plugins/vault`).
- **Repositories are Scoped**: Non-vault repositories contain only project-local code and documentation. Universal Agent Kernel rules ([ADR-0028](docs/adr/0028-universal-agent-kernel-and-clean-instruction-seam.md)) prevent personal life metadata or review state from polluting project workspaces.

## The Stamp

When starting a new project from scratch, field-kit can interview a human and stamp a standalone repository:

    bin/stamp.sh ../my-project

A stamped project is completely standalone: it forks from the template at the moment of creation, never depends on field-kit, and never calls back.

## Philosophy & Invariants

- **The agent writes. A human approves.** Nothing merges to `master` automatically, pushes to release branches, or triggers deploys.
- **Deterministic enforcement over prompt persuasion.** Behavioral constraints, syntax rules, and safety boundaries are enforced via CLI scripts, AST linters, and exit codes rather than natural language lectures ([ADR-0025](docs/adr/0025-deterministic-harness-gates-and-lean-invariant-contracts.md)).
- **State is allowed. Drag is not.** State is derived from files or append-only logs. Missed intervals are reconciled silently without punishing manual human counters.
- **Attention is the budget.** Load skills and rules on-demand. Every line in root instructions competes for attention across every session on the machine.

Agents: read [AGENTS.md](AGENTS.md).
