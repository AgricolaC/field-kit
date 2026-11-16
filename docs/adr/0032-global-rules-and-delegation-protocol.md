# 0032 — Global rules and delegation protocol

**Status:** Proposed, 2026-11-15. Decision 5's model-family preference is amended by [ADR-0033](0033-delegation-teams-and-budgets.md).

## Context

AGENTS.md mixed two kinds of rule: rules for editing field-kit, and rules meant for every repository. It loads only in field-kit sessions. No `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md` or Antigravity global rule existed, so the machine-wide invariants reached other repositories only through Claude Code hooks and whatever skills loaded.

AGENTS.md also claimed `deny-dangerous.sh` runs in Antigravity via `.agents/hooks.json`. No such file existed under `~/dev`, and `~/.gemini/config/plugins` was empty. Antigravity, where Gemini 4 Hydrogen coordinates, ran with no dangerous-command guard and no sub-agent gate.

Actual usage: Opus 5.5 or Gemini 4 Hydrogen coordinates. Hydrogen, Haiku and Sonnet do read- and write-heavy work (research, ingestion, implementation). Argon, Opus or Fable act as a persistent adversarial reviewer. ChatGPT is no longer used.

## Decisions

1. **One source for global rules.** `rules/global.md` holds the machine-wide rules. Each harness loads it through a symlink: `~/.claude/CLAUDE.md`, and `rules/AGENTS.md` inside the Antigravity plugin. `bin/check-agent-rules` fails when a link is missing or points elsewhere. AGENTS.md keeps only field-kit rules.
2. **Antigravity becomes a real harness.** field-kit installs as a global Antigravity plugin at `~/.gemini/config/plugins/field-kit` with `hooks.json` at the plugin root, running `deny-dangerous.sh antigravity` on `run_command`. `bin/check-hooks` fails when a guard named in AGENTS.md is missing from a listed harness. The plugin directory is real and holds one link per file, so discovery never follows a directory symlink. The guard answers `"ask"` for safe commands, because Antigravity reads `"allow"` as auto-approval past the user's review preset.
3. **Sub-agent gate per approved plan.** The coordinator writes a plan file (roles, models, write scopes, deliverables). After approval, `ask-subagent.sh` allows spawns that match it and asks about anything else. This replaces the per-spawn prompt.
4. **Workers return evidence; the coordinator concludes.** Research: a strong model maps sources, and their existence is checked mechanically. Weak workers convert and extract, reporting per-source counts (pages, tables, equations). A strong model reasons over the result, citing locators that `bin/check-provenance` can check.
5. **Two-pass adversarial review.** The reviewer persists through its own append-only review log, not the coordinator's chat. Each review runs a blind pass over files first, then an intent pass that reads the chat for drift. The reviewer comes from a different model family than the author where possible.
6. **Codex is frozen.** No further maintenance. It is removed once `~/.codex/sessions` has no session newer than 30 days, a date derived from file timestamps.
7. **No outcome ledger.** Skills improve through human batch reviews with a fixed four-question rubric, not measured experiments. The cost of experiments outweighs their value for a personal repository.

## Consequences

- Machine-wide rules reach every repository and both active harnesses. The rules budget grows by about 400 tokens per session.
- Antigravity spawns workers with its `swarm` tool (`action: "add"`). The exact tool name in hook payloads is unverified until a live session runs; the gate matches it by pattern and fails closed.
- Antigravity gets field-kit's rules and guards but none of its skills. Exposing skills there is a separate decision.
- ADR-0029's tier table stays superseded. Model roles are described by function in `rules/global.md`, not by benchmark.

## Glossary (CONTEXT.md)

- **Coordinator:** the session the user talks to. It writes briefs and plans, and does synthesis.
- **Worker:** a sub-agent that executes a brief. It returns evidence or a diff, never conclusions.
- **Reviewer:** a persistent adversarial sub-agent from another model family. Its memory is its review log. Not to be confused with a worker running tests.
- **Plan file:** the approved list of roles, models, write scopes and deliverables that `ask-subagent.sh` matches against.
- **Blind pass:** a review of files only, before any chat is read.
