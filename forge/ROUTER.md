# ROUTER — Which stage runs where

## The allocation principle

**Token optimization is not token minimization.** It is *allocation by leverage*:

> 1 bad line of spec = 10,000+ bad lines of code. 1 bad line of code = 1 bad line of code.

So tokens spent at the top of the funnel are ~10,000x more valuable than tokens at the bottom.
Be **lavish** during spec and review. Be **ruthless** during implementation.

**But:** leverage only licenses spending on ideas that will actually be built. Everything BEFORE
the kill gate is timeboxed and minimal — ceremony before the gate is where failure mode A hides.
**Free spending starts at GO, not before.**

## The two harnesses

| Harness | Use for | Why |
|---|---|---|
| **Claude Code (Opus)** | spec, plan, review, adversarial validation | high leverage, low token volume |
| **Antigravity (cheap)** | codebase sweeps, reading large files, log grinding, boilerplate | high token volume, near-zero leverage |

Reading a 3,000-line file to find one function is the *ideal* cheap-harness job.

**Handoff mechanism:** artifact-on-disk. The cheap harness writes `research.md`; the strong harness
reads it. This doubles as the compaction boundary — see below.

### The split is OPTIONAL, and `solo` is the default

**Not every project earns a second harness.** The handoff has real cost: a new IDE, context
re-established from zero, an artifact written and read back. On a small project that cost exceeds
the saving, and routing it through Antigravity anyway is ceremony — which is failure mode A wearing
a productive costume.

So the harness split is a **per-idea decision, made at TRACER time** and recorded in the ledger's
`Scope` column. It is decided there because that is the moment you are best-informed about the
project's true size, and informed by evidence rather than by enthusiasm.

| Scope | Meaning | Test |
|---|---|---|
| **`solo`** | Everything stays in Claude Code. **The default.** | You had to *argue* for the split. |
| **`split`** | Stages 3, 5, 8 go to Antigravity. | There is work here that is **high in tokens and low in judgment**. |

Never split the grill, the tracer verdict, the PRD, or the review. Those are leverage stages — one
bad line of spec is ten thousand bad lines of code — and a cheaper model there is a false economy.

### The handoff is mechanical, not advisory

- `/handoff <ID>` refuses unless the idea is `go` **and** has a scope. It emits a self-contained
  brief (Antigravity has none of your skills, gates, or context — the brief IS the interface),
  or tells you plainly that the idea is `solo` and needs no handoff.
- `/prd` refuses a `split` idea whose research artifact is missing, still full of template
  `<placeholders>`, uncited, or too thin to be real (`check-artifact.sh`).

That second check is the important one. **The failure mode is not Gemini doing bad research — it
is Gemini returning something research-SHAPED**, which reads fine when skimmed, and then the PRD
gets built on nothing. A pleasant-looking artifact is the dangerous one (Law 2).

## The stages

| # | Stage | Harness | Posture | Skill | Gate |
|---|---|---|---|---|---|
| 1 | Idea | Claude, cheap | 60 sec | `forge:idea-ledger` | row in `IDEAS.md` |
| 2 | Grill | Claude, strong | **30–45 min timebox** | `forge:grilling-a-spec` | assumption + audience |
| 3 | Aim | **Antigravity** | just enough to aim | ad-hoc | tracer is aimable |
| 4 | **Tracer** | either, sandboxed | **hard timebox** | `forge:tracer-bullet` | **GO / KILL / PARK** |
| — | *↑ timeboxed · ↓ free spending* | | | | |
| 5 | Research | **Antigravity** | free, but cheap harness | `superpowers:brainstorming` | `research.md` |
| 6 | PRD | Claude, **strongest** | **free** | `superpowers:brainstorming` via `/prd` | `PRD.md` |
| 7 | Kanban | Claude, strong | moderate | `superpowers:writing-plans` | tickets + contract tests + **skeletons** |
| 8 | Implement | cheap; fresh ctx/ticket | **ruthless** | `superpowers:executing-plans`, `subagent-driven-development`, `using-git-worktrees` | tests green |
| 9 | QA + review | Claude, **strongest**, **fresh context** | free | `pr-review-toolkit` agents, `axiom-referee` | human sign-off |
| 10 | Codify | Claude, cheap | cheap | `axiom-compounder` | `learnings.md` |

## Cross-cutting

- **Context ≥ 40% → compact.** Above ~40% usage, reasoning and tool-calling degrade ("the dumb
  zone"). Invoke **`axiom-compressor`**: halt, compact, emit a dense prompt, start fresh.
  Every artifact in this workflow is garbage collection, not documentation.
- **Any completion claim → `axiom-falsify`.** Claude may not declare success; only the terminal may.
  This is the primary instrument against failure mode D.
- **ML code → `axiom-defend`.** Seeds, shape assertions, device checks, gradient-flow tests.
  ML pipelines fail silently.
- **Sub-agents are context isolation, not roleplay.** Spin them up to keep the main loop under 40%
  — not to mimic a QA department.

## The gates (mechanical, not advisory)

- `/prd` refuses without a `go` row in `IDEAS.md`. (Prime Rule)
- `/prd` refuses an unclosable loop with no logged verification plan. (Criterion 6)
- Contract tests are written at ticket time, never by the implementing agent. (Anti-cheating)

## Maintaining the kit itself

The plugin runs from a **copy** in `~/.claude/plugins/cache/`, keyed by version. After editing
anything in this repo, run `scripts/sync.sh` — `claude plugin update` compares version
*numbers*, not file contents, and will serve the stale copy while reporting success. (Verified
2026-07-13: `update` printed "already at the latest version" and did not copy the edit.)

The ledger of record is **`${FORGE_LEDGER:-~/.claude/forge/IDEAS.md}`**, resolved by
`${CLAUDE_PLUGIN_ROOT}/scripts/init-ledger.sh`. It lives OUTSIDE the plugin because `sync.sh`
destroys the cached copy on every edit. Set `FORGE_LEDGER` to a git-tracked file to version it.

When a skill won't fire and you don't know why, run **`scripts/check-plugins.sh`** before
debugging anything else. Plugin state has two sources of truth — `settings.json` declares intent,
`plugins/installed_plugins.json` holds reality — and they diverge silently in both directions
(enabled-but-never-installed; flipped-underneath-you). The script diffs them and prints the fix.
Five seconds beats an hour of editing a description that was never the problem.
