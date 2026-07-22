---
name: tracer-bullet
description: Use when an idea has survived grilling and someone wants to start building it, or says "let's build this", "I want to make X", "let's start on the PRD". Runs a hard-timeboxed spike whose only deliverable is a GO or KILL decision backed by evidence. Blocks PRD writing until an idea has survived a tracer. Also trigger on "is this worth building", "should I build this", "spike this".
---

# tracer-bullet — The Kill Gate

An idea is a hypothesis. A tracer bullet is the experiment that tests it.

The output of this skill is **not a prototype**. It is a **decision**: GO or KILL, with evidence.
Code written during a tracer is expected to be thrown away. If you find yourself protecting it,
you have stopped running an experiment and started building — stop and go write the PRD.

## The Prime Rule

**No PRD may be written for an idea that has not survived a tracer bullet.**

This rule exists because writing a beautiful PRD for an idea you'll never build is the most
satisfying way to waste a weekend. Ceremony is not progress.

## Most Ideas Should Die Here

A KILL is a **successful outcome**, not a failure. It converts a vague, guilt-generating "someday"
into a closed question at a cost of hours instead of months. A tracer gate that never kills
anything is broken and should be tightened.

## Procedure

### 1. Set the timebox — before writing any code

State the timebox out loud and write it into the ledger row. Typical: 2–6 hours of focused work.
The timebox is a commitment, not an estimate. **When it expires, you decide with the evidence you
have — not the evidence you wish you had.**

### 2. Name the riskiest assumption

Every idea rests on one assumption that, if false, kills it. Not the *hardest* part — the one most
likely to be *wrong*. Write it as a falsifiable statement.

> Bad: "I assume this will be fun."
> Good: "I assume I can get sub-50ms round-trip latency from the local model on my hardware."
> Good: "I assume the plugin API exposes the hook I need."

Aim the tracer at that assumption and **nothing else**. A tracer that builds the easy parts first
is procrastination wearing a lab coat.

### 3. Build the thinnest possible end-to-end slice

Vertical, not horizontal (report, p.47). One skinny path from input to output that *touches the
risky assumption*. No polish, no error handling, no tests, no architecture. Hardcode everything you
can get away with.

### 4. Render the verdict against the criteria below

Then update `IDEAS.md` with the verdict and — if KILL — **why**. The "why" is the compounding
asset: it is how you stop having the same bad idea twice.

---

## The Kill Criteria

Derived from the operator's own history, not from a template. Every criterion is **binary** — the
word "worth it," "justify," or "mismatch" appearing in a criterion means it is not a criterion, it
is a negotiation, and 1am-you will win that negotiation every time.

Answer all of them. Any **NO** requires an explicit, written override to proceed — and an override
logged in `IDEAS.md` is itself a data point about whether these criteria are real.

**1. Assumption.** Did the riskiest assumption hold?
> **NO → automatic KILL. No further discussion, no override available.**
> This is the only criterion with no escape hatch. The tracer existed to test this one thing; if it
> failed, the tracer succeeded and the idea is dead.

**2. Audience.** Can I name, in one sentence, who this is for and in what form they encounter it
(dashboard, repo, paper figure, demo)?
> Named at **grill time**; the tracer merely checks it still holds. This is the question that,
> asked at the start, would have predicted every finished-but-untrusted project — those were the
> ones where who-it-was-for and what-they'd-see were never decided.

**3. Showable path.** Did the tracer demonstrate a plausible route to that named form — not *build*
it, but make it look **reachable** within the time ceiling?

**4. Opportunity cost.** Looking at `IDEAS.md` right now, would I build this **before** the
next-best idea in the ledger?
> Not "is it good" — **"is it first."** This is the only honest question when you have more ideas
> than time, and it is the one that makes the ledger load-bearing rather than decorative.

**5. Type slot.** Choose **exactly one** at grill time — never both. (A criteria matrix is a garden
you will tend instead of building; the cap of one is deliberate.)
> - *Research-adjacent:* Does this produce something **citable, reusable in my actual research, or
>   portfolio-legible** to an academic audience?
> - *Product/tool:* Is there **one concrete payoff channel** — real users, revenue, or daily
>   personal use — that is **specific, not hypothetical**?

**6. Closable loop — a priced cost, not a kill.** Can an agent verify its own work here?
> - **YES** → proceed. The project has a closed loop; the agent can check itself, and "done" will
>   be a green check rather than a feeling.
> - **NO** → **not a kill — but you must name the manual verification plan before GO.** Write it
>   into the ledger row: *what* you will check by hand, *how often*, and *how long it takes each
>   time*.
>
> This is deliberately not fatal. Fun is not unit-testable; a game may legitimately have an
> unclosable loop, and a criterion that kills every game you love is a criterion you would simply
> ignore. But an unclosable loop means **you are the test suite, forever** — and that is precisely
> the mechanism by which quality became hit-or-miss (failure mode D). The cost does not disappear
> when you decline to look at it.
>
> So the criterion stays **binary** — *"have I declared the manual verification plan?"* — and it
> makes the cost **visible and pre-committed at GO**, rather than discovered at 2am in month three.

---

## Verdict

Record exactly one:

- **GO** — proceed to Stage 5 (PRD). State which criteria passed and what the tracer proved.
- **KILL** — update `IDEAS.md` with status `killed` and the reason. Then **delete the tracer code.**
  Keeping it is how a killed idea comes back to haunt you as a half-finished folder.
- **PARK** — the assumption held but the timing is wrong (blocked on a dependency, a skill you
  don't have yet, or another idea outranks it). Record what would have to change to revive it.
  Use sparingly: PARK is the coward's KILL, and a ledger full of PARKs is a ledger that isn't working.

## Writing the Verdict to the Ledger

The verdict is not real until it is in the ledger of record. Resolve its path with:

```bash
bash "${CLAUDE_PLUGIN_ROOT:?forge: set CLAUDE_PLUGIN_ROOT to the plugin dir (Antigravity: export it, see README)}/scripts/init-ledger.sh"
```

Never a relative path, and never a path under `${CLAUDE_PLUGIN_ROOT}` itself — the plugin copy in
`~/.claude/plugins/cache/` is destroyed on every sync, and a verdict written there is a verdict
you will lose.

Update the row:

- **GO** → `Status: go`. Set `Loop` to `closed`, or to `manual: <the verification plan>`
  if criterion 6 came back NO. **A `go` row with an empty `Loop` column is invalid and
  `/prd` will refuse it** — that is criterion 6's mechanical enforcement.
  **Also set `Scope`** — see below. A `go` row with an empty `Scope` is refused by `/handoff`.
- **KILL** → `Status: killed`. Write the reason in `Verdict / Why` using the mandatory structured format: `[Assumption: X] [Verdict: Y] [Revive: Z] [Audience: W]`. **CRITICAL:** Do NOT drop load-bearing execution specifics (test names, thresholds, marker strings, PR/branch numbers) by paraphrasing them into generic verbs. The Revive/Verdict brackets must retain the exact handles needed to restart the work. Then **delete the tracer code.** Keeping it is how a killed idea returns as a half-finished folder.
- **PARK** → `Status: parked`. Record the block using the same mandatory `[Assumption] [Verdict] [Revive] [Audience]` format, preserving all load-bearing handles.

### Density rule for terminal Verdict / Why (KILL / PARK / SHIPPED)

The ledger is re-read on every `/idea` / `/grill` / `/tracer` / `/prd`. Multi-paragraph
grill/tracer transcripts in a *terminal* row are pure token tax after the decision is made.

- **One dense line** in the structured brackets above — not a session diary.
- Keep handles (A1/A2, marker strings, revive steps). Drop narrative scaffolding
  ("GRILL 2026-…", "Criterion 1 YES:", "the operator explicitly rejected…").
- Kit-level insights that generalize belong in `learnings.md`, not duplicated in the cell.
- Free-text cells still **must not contain `|`** (same rule as idea-ledger pitches).

## On GO, also set Scope — `solo` or `split`

**Decide this HERE, and nowhere else.** You have just spent a timeboxed spike with your hands in
the real code, so this is the moment you are best-informed about how big the thing actually is —
and informed by *evidence* rather than by how excited you are. Ask before the tracer and you are
guessing. Ask at PRD time and you are already committed, and you will pick whichever answer is
convenient.

**`split`** — the bulk stages (3 aim, 5 research, 8 boilerplate) go to the cheap harness
(Antigravity/Gemini). Choose it when the tracer showed you at least one of:

- a codebase or corpus too large to hold in context (you found yourself grepping, not reading)
- a research question answerable only by reading a lot and reporting a little
- a large volume of mechanical implementation once the contract tests exist

**`solo`** — everything stays in Claude Code. Choose it when the project is small enough that the
handoff costs more than it saves: a new IDE, context re-established from nothing, an artifact
written and read back. **`solo` is the default and it is not a lesser answer.** A two-thousand-line
tool does not need a second harness; routing it through one is ceremony, and ceremony is failure
mode A wearing a productive costume.

> The test, in one line: **is there work here that is high in tokens and low in judgment?**
> If yes, `split`. If you have to argue for it, the answer is `solo`.

Never `split` the grill, the tracer verdict, the PRD, or the review. Those are leverage stages —
one bad line of spec is ten thousand bad lines of code — and a cheaper model there is a false
economy, not a saving.
