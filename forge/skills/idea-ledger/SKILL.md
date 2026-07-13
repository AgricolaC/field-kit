---
name: idea-ledger
description: Use when the user has a new project idea, says "I have an idea", "what if I built", "would it be cool if", "I want to make", or is visibly generating ideas. Logs the idea to IDEAS.md in under 60 seconds WITHOUT triggering research, design, or planning. Also use when the user asks "what should I work on" or wants to review their idea backlog.
---

# idea-ledger — Capture Without Commitment

An idea in your head competes for attention with the idea you are actually building.
The ledger's job is to get it OUT — onto disk, off your conscience — so it stops taxing you.

## The Rule: Logging Is Not Starting

When an idea arrives, you log it. You do NOT:
- research it
- design it
- estimate it
- discuss whether it is good

All of that is downstream, and doing it here is failure mode A wearing a productive costume.
**Under 60 seconds. One row. Move on.**

## The ledger of record

**Never a relative path, and never a path inside the plugin.** Resolve it — every time — with:

```bash
bash "${CLAUDE_PLUGIN_ROOT}/scripts/init-ledger.sh"
```

which echoes the ledger path and seeds it on first use. It resolves `$FORGE_LEDGER` if set,
otherwise `~/.claude/forge/IDEAS.md`.

The plugin executes from a *copy* in `~/.claude/plugins/cache/`, and that copy is destroyed and
recreated every time the plugin is synced. A row appended anywhere under `${CLAUDE_PLUGIN_ROOT}`
is a row you will lose. The ledger is per-user state that must outlive the cache — which is why
it lives outside the plugin, and why you ask the script where it is instead of assuming.

## Procedure

1. Ask ONLY for the one-line pitch, if not already obvious from what the user said.
2. Ask ONLY the type: `research` or `tool`. (This selects kill criterion 5 later.)
3. Append a row to the resolved ledger path with status `logged`. Leave Loop and
   Verdict empty.
4. Say what was logged, in one sentence. Then STOP.

Do not offer to research it. Do not ask if they want to start. If they want to start,
they will say so — and then the next step is `/grill`, not code.

## Reviewing the backlog

When asked what to work on, show the ledger sorted by status. The only question that
matters is criterion 4: **"is it first?"** — not "is it good?"
