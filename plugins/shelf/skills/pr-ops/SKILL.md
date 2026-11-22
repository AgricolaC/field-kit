---
name: pr-ops
description: "PR lifecycle playbooks (modernize, takeover, babysit and comments, full-stop) and the pr-wait event watcher. Human-merge only."
disable-model-invocation: true
source: t3dotgg/tstack
---

Shelf rationale: bundles PR lifecycle playbooks (modernize, takeover, babysit, comment attribution, and full-stop handoff) plus the `pr-wait` watcher; promote to `plugins/craft/` when a session reaches for PR lifecycle automation and finds it missing.

<!--
# ---------------------------------------------------------------
# VENDORED: Adapted from `t3dotgg/tstack`; re-derive rather than patching blindly.
#   Source:    https://github.com/t3dotgg/tstack
#   Path:      skills/{modernize,takeover,babysit-pr,leaving-pr-comments,full-stop,full-send}/SKILL.md
#   Commit:    11e37a74d0a6868c121cd0910ab2b3bd9873b92a  (2026-11-11)
#   Author:    Theo Browne
#   License:   MIT
#   Adapted:   plugins/shelf/skills/pr-ops/: consolidated into one deferred Topology C hub
#   Deviation: 65 lines: consolidated 6 upstream skills into one deferred shelf router, stripped full-send auto-merge, and de-hardcoded gating bots in scripts/pr-wait
# ---------------------------------------------------------------
-->

# PR Ops

Run PR lifecycle operations from update through handoff without auto-merging.

## Hard invariants

- **Human-merge only.** Never merge, enable auto-merge, enter a merge queue, push to a default branch, or bypass branch protection unless the user explicitly asked for it in this session.
- **No unqualified force push.** Rebase updates use `--force-with-lease` pinned to the head SHA observed before rebasing.
- **Single watcher per PR.** Use `watch_pull_request` in T3 Code, or `pr-wait` everywhere else. Never run both on the same PR, and never write a custom polling or `sleep` loop.
- **Verify before acting.** Read live PR state and source files before applying bot feedback or rebasing an old branch.

## Playbook router

| Situation | Reference |
|---|---|
| Rebase or evaluate whether a stale PR still belongs | [`references/modernize.md`](references/modernize.md) |
| Take over an existing PR, branch, or agent thread | [`references/takeover.md`](references/takeover.md) |
| Monitor CI and reviews, triage bot findings, post PR comments | [`references/babysit-and-comments.md`](references/babysit-and-comments.md) |
| Finish work end-to-end and stop at a verified merge-ready handoff | [`references/full-stop.md`](references/full-stop.md) |

## Event watcher (`pr-wait`)

Outside T3 Code, watch one PR with:

```bash
${CLAUDE_PLUGIN_ROOT}/skills/pr-ops/scripts/pr-wait <pr> [--repo owner/name] [--until ready|green|any-change] [--interval 20] [--gating-bots bot1,bot2]
```

- `--until ready` (default): waits for required checks to pass and zero unresolved review threads. Pass `--gating-bots greptile,macroscope` only when the repo uses gating review bots.
- `--until green`: waits for required checks only.
- `--until any-change`: exits after the first poll that prints an event.
- Exit codes: `0` ready or merged, `1` action needed (failed check, `DIRTY`, `BEHIND`, unresolved threads, closed, or unreachable), `2` bad arguments or lock collision.

State and lock files live in `~/.local/state/pr-wait/`. Restart `pr-wait` after pushing or resolving an exit `1`; it remembers previously reported events across restarts.
