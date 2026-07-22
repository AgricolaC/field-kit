# Idea Ledger

Append-only. Logging an idea takes under 60 seconds. Logging is NOT starting.

**Status vocabulary (binding — `scripts/gate.sh` parses these):**
`logged` → `grilled` → `tracer` → `go` | `killed` | `parked` → `building` → `shipped`

- `go` is the token `/prd` checks for. No `go` row, no PRD.
- `killed` REQUIRES a reason. The reason is the compounding asset — it is how you stop
  having the same bad idea twice.
- `parked` is the coward's `killed`. A ledger full of parks is a ledger that isn't working.

Column meanings:
- **Type** — `research` or `tool`. Selects which type-slot kill criterion applies (criterion 5).
- **Loop** — `closed` or `manual: <plan>`. If `manual`, the verification plan MUST be written
  here (criterion 6). `/prd` refuses without it.
- **Scope** — `solo` or `split`. Set at TRACER time, on GO. Decides whether the bulk stages go to
  the cheap harness. `/handoff` refuses a `go` row that never set it.
- **Project** — comma-separated kebab tags (no pipes, no spaces; commas only as separators).
  Empty = untagged/legacy; untagged rows surface in every `/forge:ls` view. Cross-cutting tags
  (`venture`) coexist with specific ones (`football`) — a row is findable by either.

> **Column order is a contract.** `gate.sh` reads Status and Loop by INDEX (fields 5 and 7),
> `handoff.sh` reads Scope (field 9), and `view.sh` reads Project (field 10). New columns get
> APPENDED. Inserting one mid-table silently shifts the indices and the gate starts reading the
> wrong cell — which fails closed, refuses everything, and still passes every refuse-test. See Law 1.
>
> **No `|` inside free-text cells** (Pitch, Verdict/Why, Loop plans). Pipes are the delimiter;
> a pipe in data shifts columns and can forge a false Status for the gates. Write `/` or `or`.
> Terminal (killed/parked/shipped) Verdict/Why is one dense structured line — not a transcript.

| ID | Date | Pitch (one line) | Status | Type | Loop | Verdict / Why | Scope | Project |
|----|------|------------------|--------|------|------|---------------|-------|---------|
| 9 | 2026-07-15 | port claude-kit to Codex skills | parked | tool | | [Assumption: Codex implicit-trigger rate + sandbox survival hold.] [Verdict: PARK — domain untested; blocked on interactive `codex login`. Mechanical port done (axiom-falsify → .agents/skills; marker TRACER-MARKER-1943c4fc).] [Revive: install @openai/codex, `codex login`, then A1 (5x implicit, need 4/5), A2 (refuse-success-on-broken-script), R1 (control without skill).] [Audience: operator driving Codex.] | | claude-kit |
| 10 | 2026-07-15 | Prune killed/parked rows out of IDEAS.md to cut bloat/token waste, and audit learnings.md to keep it scoped to plugin/forge/axioms learnings rather than project-specific ones | shipped | tool | closed | SHIPPED 2026-07-22. Condensed terminal Verdict/Why cells to dense structured form; learnings.md already has SCOPE GUARDRAIL (no project-specific entries). Write-side density rule + pitch pipe-strip added to tracer/idea-ledger. Assumption held: compressed reasons retain stop/revive power. | solo | claude-kit |
| 11 | 2026-07-15 | Split the idea ledger by scope: a persistent claude-kit/general log vs. per-project idea logs, so working in one project does not surface unrelated-project ideas | shipped | tool | manual: 1-week two-project trial after shipping; tell = catching myself keeping a side file or copying rows out to see one project's ideas; ~0 min (passive, during normal use); tell fires means assumption failed and physical separation gets re-grilled | SHIPPED 2026-07-15. Rejected physical split (breaks invariants); resolved via Project column + filtered view. | solo | claude-kit |
| 12 | 2026-07-15 | Monetize the entire plugin. | logged | research | | | | claude-kit |
| 13 | 2026-07-15 | Add a semantic check to check-artifact.sh so cited file:line/URLs must resolve, not just match a regex — catch confident-but-wrong artifacts, not only vacant ones | shipped | tool | closed | SHIPPED 2026-07-15. Rejection filter for non-resolving cites (not a truth-check). Absolute paths/URLs exempt. | solo | claude-kit |
| 14 | 2026-07-15 | Migrate the idea ledger from awk-parsed markdown to a structured store (JSONL/SQLite) so column invariants are enforced structurally instead of by positional pipe-parsing | killed | tool | closed | [Assumption: md+awk column fragility costs enough to rewrite every gate/view/test.] [Verdict: KILL 2026-07-22. No new corruption class after pipe-injection fix (column-count guard + write-side pitch pipe-strip). Migration forfeits git-diffability and awk ergonomics for a personal single-writer log.] [Revive: a corruption class the guard cannot cheaply catch, or multi-writer concurrency appears.] [Audience: operator running forge gates.] |  | claude-kit |
| 15 | 2026-07-15 | UMBRELLA (killed): automate transport between harnesses — programmatic Antigravity handoff / ralph execution engine / auto re-poking loop | killed | tool | closed | [Assumption: harnesses expose a drivable surface for automated transport.] [Verdict: KILL — category error. Umbrella of #16+#17. F1: Antigravity has only ANTIGRAVITY_* env vars, no headless entrypoint. Persistence = file substrate + native ports (#9), not an inter-harness wire. See learnings.md 2026-07-15 strategy.] [Revive: headless CLI/API, MCP bridge, or shared orchestrator enables direct inter-harness comms.] [Audience: multi-harness forge users.] |  | claude-kit |
| 16 | 2026-07-15 | Introduce 'ralph' skills as an isolated execution engine. | killed | tool | closed | [Assumption: one real tool unifies plugin DONE-promise + Huntley headless context-clearing loop.] [Verdict: KILL — PRD targeted a phantom hybrid; no single tool does both. Merged into #15.] [Revive: re-tracer approach A (in-session plugin) or B (build headless scaffolding) alone.] [Audience: operator running forge execution.] | solo | claude-kit |
| 17 | 2026-07-15 | Add automatic persistence (re-poking loop) to the Antigravity handoff mechanism. | killed | tool | closed | [Assumption: a re-poking loop can auto-drive Antigravity research handoffs to completion.] [Verdict: KILL — merged into #15. Even with a drivable surface, research has no machine-checkable done-signal (Ralph honor-system trap).] [Revive: same as #15, plus a machine-checkable research done-signal.] [Audience: split-scope forge users.] |  | claude-kit |
| 18 | 2026-07-15 | Vendor a thin copy of the 5 superpowers skills forge references so forge is self-contained. | killed | tool | | [Assumption: vendored superpowers copy yields materially better PRDs than graceful degrade.] [Verdict: KILL — permanent fork of moving MIT upstream; declare superpowers a dependency instead. Verbatim-vs-standalone was contradictory (F2).] [Revive: upstream breaking change destroys graceful degrade.] [Audience: operator running /forge:prd.] | | claude-kit |
| 19 | 2026-07-15 | Add a dark mode to improve the site with a Roasted Espresso & Burnt Copper palette | shipped | tool | closed | SHIPPED 2026-07-21. Option A palette (#1C130D / #E08546) via CSS vars in global.css, anti-FOUC in Layout.astro, Navbar toggle. | solo | my-portfolio |
| 20 | 2026-07-20 | Two-world portfolio: research-paper editorial professional site (static Astro) + a windowed retro-futurist "anomaly bureau" OS as the creative back room, with the existing Pip-Boy embedded as a recovered-artifact iframe; blog routes between the two by frontmatter tag. | shipped | tool | manual: visual QA per migrated page | SHIPPED 2026-07-20. Astro paper-editorial + Svelte 5 EmberOS island; design tokens, thesis project pages, masthead metrics. | solo | my-portfolio |
| 21 | 2026-07-21 | Document the portfolio color palette evolution (from original Pip-Boy dark CRT to Palette 3 warm terracotta parchment) as a design journey blog post | grilled | research | | GRILL 2026-07-21. RISKIEST ASSUMPTION: purely technical ML/DS evaluators skip design posts; value needs design-minded tech leads + human-centric peers + AI evaluators, via concrete color psychology (5 palette personas). AUDIENCE+FORM: those readers on /blog as a philosophical design essay. NEXT: /tracer. | | my-portfolio |
| 22 | 2026-07-21 | Blog post: Leveraging Astro Islands with Svelte 5 to build isolated interactive OS experiences inside static websites | grilled | research | | GRILL 2026-07-21. RISKIEST ASSUMPTION: engineers find the pattern (zero-JS Astro shell isolating a Svelte 5 window-manager OS island) novel and problem-solving, not trivial framework docs — backed by 0kb main-site JS vs interactive /bureau. AUDIENCE+FORM: engineers/peers/hiring managers via LinkedIn/web, technical case study on /blog. NEXT: /tracer. | | my-portfolio |
