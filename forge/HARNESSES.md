# forge across harnesses

The `forge` CLI (`forge/bin/forge`) is the universal **explicit floor**: every stage is reachable
as `forge <verb>` on any harness that has a shell. Auto-firing (a skill triggering from its
description, no command typed) is a **bonus** taken only where the harness supports it natively.

## Setup (any harness with a shell)

Put the dispatcher on PATH, or call it by path:

```bash
export PATH="$PATH:/absolute/path/to/claude-kit/forge/bin"
forge ls
# or, without PATH changes:
bash /absolute/path/to/claude-kit/forge/bin/forge ls
```

The dispatcher self-resolves its root, so `CLAUDE_PLUGIN_ROOT` need not be set.

## Capability matrix

| Harness | Explicit floor (`forge <verb>`) | Auto-fire | Adapter |
|---|---|---|---|
| Claude Code | yes (also native slash commands) | yes (native) | `.claude-plugin/plugin.json` |
| Codex | yes | UNVERIFIED — conformance-time | `.agents/skills.json` + PATH |
| Grok Build | yes | unmeasured (bonus) | `scripts/install-grok.sh` + `grok plugin install` (`./forge`, `./axiom`); verify `scripts/check-grok.sh` |
| Antigravity | yes (shell exposed) | UNVERIFIED — conformance-time | rules/command file → `forge <verb>` |
| Local LLM | yes | n/a | the `forge` CLI itself |

## Per-harness conformance checklist (run once per harness)

For each harness, record PASS/FAIL:

1. **Explicit floor (REQUIRED):**
   - `forge ls` prints the ledger view.
   - `forge grill <id>` prints the grilling-a-spec skill body + the resolved ledger row.
   - `forge prd <logged-id>` REFUSES (exit 1) with the Prime Rule reason.
   - `forge prd <go-id>` prints the prd-writer skill.
   If all pass, the harness has full explicit parity.
2. **Auto-fire (BONUS):** with no command typed, does describing the task ("grill this idea")
   cause the host agent to invoke the skill on its own? Record the observed rate over 5 prompts
   (this is #9's untested assumption; a "no" is a documented downgrade, not a failure). For Grok, auto-fire is optional measurement, not a port failure.
