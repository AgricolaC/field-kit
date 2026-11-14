# field-kit

field-kit is the private companion for every repository on this machine.

It is installed once as a local marketplace pointed at this clone, and its plugins are enabled globally. Editing a file here immediately affects subsequent sessions across all harnesses. Verify locally before saving.

## Harnesses

Capabilities and skills map across three active environments:
- **Claude Code**: Discovered via local marketplace plugins (`plugins/<plugin-name>`).
- **Codex**: Discovered via symlinked skill directories (`bin/setup-codex`) and `agents/openai.yaml`.
- **Antigravity**: Discovered via global configuration injection and native skill discovery.

## Invariants

- **The agent writes. A human approves.** Nothing here merges to master on its own, pushes to a release branch, or triggers a deploy.
- **Fail-closed sub-agent gate.** Sub-agents are never spawned without asking. Propose a structured plan (roles, write scopes, models, deliverables) for human approval (modify, approve, reject) before any delegated work begins.
- **Fail-closed guards.** `plugins/core/hooks/deny-dangerous.sh` runs as a machine-wide pre-tool hook in Claude Code and Codex, and per-project in Antigravity via `.agents/hooks.json`. `ask-subagent.sh` holds the sub-agent gate in Claude Code.
- **State is allowed. Drag is not.** Derive state from files or append-only logs. Never mandate manual human counter tracking; reconcile missed intervals silently.
- **Deterministic enforcement over prompt persuasion.** Never lecture agents in natural language on constraints that can be locked via CLI scripts, AST linters, or exit codes.

## Personal & Project Seam

- **The Vault is the Personal Companion**: Overarching life pursuits, lifelong learning, and cross-project knowledge synthesis belong in the Obsidian Vault at `~/Documents/Obsidian Vault` (`plugins/vault`).
- **Repositories are Scoped**: Non-vault repositories contain only project-local code and documentation. field-kit owns the vault engine's source as a sub-project (`plugins/vault/pyproject.toml`, gated by `bin/check-vault`); the vault owns its data and the projected copy in `.understory/scripts` ([ADR-0031](docs/adr/0031-vault-engine-sub-project-in-place.md)).

## Capability Domains & Routing

- **Start at `core:flow`** when work is unshaped, exploratory, or crosses multiple domains. When tasks have a settled shape, proceed using domain skills and plugins routed during exploration and/or standard `craft` playbooks ([ADR-0026](docs/adr/0026-adaptive-capability-routing.md)).
- **Domain Topology**:
  - *Engineering Substrate*: `core` (routing/guards), `craft` (TDD/refactoring), `factory` (scaffolding), `meta` (harness/skills).
  - *Production Craft*: `web`, `mobile`, `design`, `seo`, `studio` (frontends, visual systems, media pipelines).
  - *Research & Computation*: `research` (literature/provenance), `science-*` (math, sim, data, viz).
  - *Personal Knowledge*: `vault` (life tracking, concepts, and `vault:learn` for all learning, including languages).
- **Shelf**: The off-by-default inbox for unintegrated or experimental skills; new skills enter through the shelf. Broken or misrouting skills are fixed (with an eval case via `bin/check-evals`) or deleted, never parked in the shelf. Promoting or deleting skills requires human approval ([ADR-0027](docs/adr/0027-backbone-consolidation-and-ondrej-retirement.md)).

## Research Runtime

When conducting scientific literature review, modeling, or synthesis:
1. **Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying.
2. **Provenance output always.** Every retrieval and derivation terminates with an auditable provenance block.
3. **Fail visible, not plausible.** Never mask empty results, edge cases, or partial failures with plausible fabrications.
Downstream conceptual synthesis connects to the Obsidian Vault (`plugins/vault`).

## Verifying

- Manifest & rule integrity: `bin/check-manifests` and `bin/check-agent-rules`.
- Core suite: `bin/check-core`.
- The smallest proof that the change works. Run the tests for what you touched.

## Adding to this file

Two bars, because there are two kinds of line here:
- **A correction earns a line after the second time.** Once is a mistake, twice is a pattern.
- **A hazard earns a line the first time**, if the damage cannot be undone.
Everything else goes behind a skill. Every line here loads in every session and makes every other line weaker.
