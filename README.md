# field-kit

The private companion for every repository on this machine.

field-kit bundles machine-wide agent rules, fail-closed safety guards, macOS Seatbelt and microVM sandboxing (`fk-sandbox`, `fk-box`), a cross-harness skill script launcher (`fk-run`), modular skill plugins, a standalone project stamper, and thin Obsidian vault hubs wired to the standalone `understory` engine (`~/dev/understory`). It installs once from one clone and runs across all repositories and harnesses.

## Harnesses

field-kit supports two active harnesses from one clone:

- **Claude Code**: Loads the local marketplace plugins in `plugins/<name>` and the global rules from `~/.claude/CLAUDE.md`.
- **Google Antigravity** (including T3 Code Antigravity homes): Loads field-kit as a global plugin in `~/.gemini/config/plugins/field-kit` (and `<T3 Antigravity home>/config/plugins/field-kit`), with global rules and `hooks.json` at the plugin root. Agents read skills by path.
- **Codex** (frozen): Not maintained. `bin/setup-codex` remains for reference, and `bin/check-agent-rules` warns once `~/.codex/sessions` has no session newer than 30 days.

Run `bin/setup-global` to link the global rules and Antigravity plugin from the main clone.

## Guards and sandboxing

Both active harnesses share three fail-closed `PreToolUse` guards, verified by `bin/check-hooks`:

- **Command guard** (`plugins/core/hooks/deny-dangerous.sh`): Blocks irreversible shell commands matched against `plugins/core/hooks/dangerous-patterns.txt`.
- **Sub-agent plan gate** (`plugins/core/hooks/ask-subagent.sh`): Holds sub-agent spawns until the user approves a plan file (roles, models, write scopes, and spawn budget). Its `PostToolUse` path records each matched spawn to `trace.sqlite` for reporting via `bin/fk-trace`.
- **File-ops guard** (`plugins/core/hooks/guard-file-ops.sh`): Wraps built-in read, write, edit, and search tools that run outside OS shell sandboxes. Always denies reads and searches on credential files (`~/.ssh/*`, `~/.config/gh/`, `~/.git-credentials`, `~/.netrc`, model-trials keys), denies writes to `.git/` metadata and gate state, and enforces active role `write_scope` boundaries.

On macOS, `bin/fk-sandbox` runs a command inside a `/usr/bin/sandbox-exec` Seatbelt profile compiled from a plan role or explicit `--allow-write` paths, with protected-path denies, optional `--no-net` network isolation, and credential environment stripping. For Claude Code's native Seatbelt sandbox, `bin/setup-claude-sandbox --dry-run` (or `--apply`) merges [harness/claude/sandbox-settings.json](harness/claude/sandbox-settings.json) into `~/.claude/settings.json`.

## Plugins

Skills compete for model attention on every turn. field-kit splits skills between auto-invocable entry points and explicit-only deferred skills (`disable-model-invocation: true`), paired with adaptive routing ([ADR-0026](docs/adr/0026-adaptive-capability-routing.md)) and progressive disclosure (`SKILL.md` plus `references/` and `scripts/`).

Nine active plugins are grouped into four clusters (skills invoke bundled scripts portably via `~/.local/bin/fk-run`, linked by `bin/setup-global`, [ADR-0038](docs/adr/0038-cross-harness-fk-run-script-contract.md)):

1. **Engineering substrate**
   - `core`: Adaptive router (`flow`), planning and inquiry (`writing-plans`, `brainstorming`, `grilling`, `to-questionnaire`, `wait-what`), plan-gated delegation (`delegate`, including pair, wide, and bounded council review shapes), deferred `action-first` and `domain-modeling`, and the three cross-harness safety hooks.
   - `craft`: Software engineering playbooks (`tdd`, `codebase-design`, `code-review`, `bug-fix`, `code-archaeology`, `how`, `prototype`, `research`, `unslop`).
   - `factory`: Project values `interview`, deferred `compression-stack`, and the standalone repository stamper.
   - `meta`: Skill authoring (`writing-skills`), plugin auditing (`plugin-review`), zero-dependency mechanism harvesting (`cannibalize`), and deferred `onboard` and `wizard`.

2. **Production craft**
   - `web`: Live-docs-first web engineering hub (`web`, covering framework and package version lookup alongside security, payments, and client/server boundaries).
   - `design`: Visual craft hub (`design`, with five lenses including presentations) and technical, WCAG, performance, and SEO auditing (`audit`).
   - `studio`: Deferred creative direction hub (`director`) and HTML-to-MP4 motion graphics (`openfilm`).

3. **Research and computation**
   - `research`: Five workflow-staged hubs backed by deterministic CLI scripts, with auto-invocable `paper-lookup` and `peer-review` and deferred `literature-review`, `quant`, and `publish`.

4. **Personal knowledge**
   - `vault`: Four thin Obsidian hubs, with auto-invocable `life-interview` and `learn` and deferred `ingest` and `ops`, plus fail-open `SessionStart` hooks and `.mcp.json` wired to `understory-mcp`. The Python vault engine (retrieval, semantic search, study/SRS cockpit, biometrics, Pulse daemon, and projection) lives in its standalone repository `~/dev/understory` ([ADR-0037](docs/adr/0037-extract-understory-vault-engine.md)).

New third-party skills stage in `plugins/shelf` (off by default; currently holds `pr-ops`). Retired plugins (`mobile`, `seo`, `science-data`, `science-math`, `science-viz`) remain archived at git tag `pre-minimalism-2026-11`; `science-sim`, `research:timesfm`, and legacy scripts remain archived at `pre-great-trim-2026-12` ([ADR-0039](docs/adr/0039-immediate-trim-verified-eval-isolation-and-hook-fast-path.md)). Portable downstream bundles live under `distributions/`.

## Personal and project seam

- **The vault is the personal companion**: Life pursuits, lifelong learning, and cross-project knowledge synthesis belong in the Obsidian vault at `~/Documents/Obsidian Vault` (`plugins/vault`).
- **Repositories stay scoped**: Non-vault repositories hold only project-local code and docs. Global rules ([rules/global.md](rules/global.md), [ADR-0028](docs/adr/0028-universal-agent-kernel-and-clean-instruction-seam.md)) keep personal life metadata and review state out of project workspaces.

## Stamping a new project

To start a new project from scratch, stamp a standalone repository:

```sh
bin/stamp.sh ../my-project
```

`bin/field-kit new ../my-project` invokes the same stamp engine. A stamped project forks from the template at creation time, stages its own executable `.agent-guard/deny-dangerous.sh`, never depends on field-kit, and never calls back.

## Verification

Repo gates in `bin/` check integrity locally and in CI:

- `bin/check-manifests`, `bin/check-hooks`, `bin/check-agent-rules`: Marketplace manifests, cross-harness guard parity, and global rule symlinks.
- `bin/check-core`, `bin/fk-eval budget`, `bin/fk-eval task-lint`: Core library tests, always-on context budget ratchet, and Harbor eval task verification (vault engine tests live in `~/dev/understory/bin/check-vault`).
- `bin/check-evals`, `bin/check-reachable`, `bin/check-routable`, `bin/check-intake`: Routing evals, skill reachability, and shelf intake rules.
- `bin/check-skill-cli`, `bin/check-provenance`, `bin/check-notice`, `bin/check-prose`: CLI/script alignment, upstream provenance and [NOTICE](NOTICE), and Markdown prose checks.

## Philosophy

- **The agent writes. A human approves.** Nothing merges to a default branch, pushes to release branches, or deploys unless asked in that session.
- **Deterministic enforcement over prompt persuasion.** Safety boundaries, syntax rules, and hook parity are enforced by CLI scripts, hooks, and exit codes rather than prose reminders ([ADR-0025](docs/adr/0025-deterministic-harness-gates-and-lean-invariant-contracts.md)).
- **State is allowed. Drag is not.** State comes from files or append-only logs. Missed intervals reconcile silently without punishing manual counters.
- **Attention is the budget.** Load skills and rules on demand. Every line in global instructions competes for attention in every session on the machine.

Agents: read [AGENTS.md](AGENTS.md).
