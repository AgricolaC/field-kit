# learnings.md

> **SCOPE GUARDRAIL:** Entries must be scoped to plugin/sync/forge mechanics and axioms. Do not log project-specific learnings here.

Append-only. `axiom-compounder` writes here. Every entry is a rule paid for with debugging time.

---

## 2026-07-13 — A directory-source plugin is a COPY, not a live mount

**Rule:** After editing anything under `~/dev/claude-kit/`, run `scripts/sync.sh`
before concluding a skill is broken.

**Why:** `claude plugin install` copies the source directory into
`~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/`. The cache is keyed by
**version**, so `claude plugin update` compares version *numbers*, not file *contents* —
at an unchanged version it reports "already at the latest version" and continues serving
the stale copy. `install` over an existing plugin is likewise a no-op. Only
uninstall-then-install forces a fresh copy.

**The trap:** a stale cache is indistinguishable from a skill whose description doesn't
trigger. You will debug the description for an hour. The file on disk was right the whole time.

---

## 2026-07-13 — `claude plugin uninstall` resolves by bare name, not by marketplace

**Rule:** Always pass the fully-qualified id, and verify `installed_plugins.json` afterward.

**Why:** with both `axiom@local` and `axiom@claude-kit` installed, running
`claude plugin uninstall axiom@local` removed **`axiom@claude-kit`** — the wrong one — and
left `axiom@local` in place. It matched on the bare name `axiom`. The uninstall reports
success either way, naming only the bare plugin (`"Successfully uninstalled plugin: axiom"`),
so the output does not reveal which registration actually died.

**The trap:** this silently un-does a migration you just verified. Check the resolution paths,
don't trust the success message.

---

## 2026-07-13 — settings.json declares intent; it does not install anything

**Rule:** `extraKnownMarketplaces` + `enabledPlugins` are *declarations*. The runtime state
lives in `~/.claude/plugins/known_marketplaces.json` and `installed_plugins.json`, and it does
not materialize on its own. Run `claude plugin marketplace add <path>` and
`claude plugin install <plugin>@<marketplace>`.

**Why:** after hand-editing settings.json to register claude-kit and enable `axiom@claude-kit`,
no axiom skill loaded — because the plugin had never been *installed* from that marketplace.
The enable flag pointed at something the runtime had never heard of. A restart would not
have fixed it.

**The generalization (this is the actual lesson):** plugin state has **two sources of truth**,
and they diverge **silently, in both directions**:

| | file | failure shape |
|---|---|---|
| **Intent** | `~/.claude/settings.json` | *enabled but never installed* — flags point at nothing; no skills load |
| **Reality** | `plugins/installed_plugins.json`, `known_marketplaces.json` | *flipped underneath you* — a plugin quietly goes `false` and you never notice |

Both shapes hit in one session: the install failure above, and `github@claude-plugins-official`
silently flipping to `false` mid-task. Neither announces itself; both cost a debugging session.

**Guard:** `scripts/check-plugins.sh` diffs reality against intent and prints the fix
command. Run it whenever something feels off — five seconds instead of an hour. The point is not
the script; it is that **any config with two sources of truth needs a differ**, or the divergence
is only ever discovered by its symptoms.

---

## 2026-07-13 — Assigning to an awk field silently rebuilds `$0` with OFS

**Rule:** To trim a field for comparison, copy it first (`t = $2; gsub(...,"",t)`). Never
`gsub()` directly into `$2` if you intend to `print` the whole record afterwards.

**Why:** writing to any field makes awk reconstruct `$0` by joining fields with `OFS` —
a space by default. In `gate.sh` this stripped the `|` delimiters out of the ledger row before
it was printed, so every downstream field lookup returned empty.

**The trap — this is the important part:** the gate then *refused everything*, and **5 of the 7
tests still passed.** They were the refuse-cases: empty status ≠ `go`, so the gate said no, which
is what they asserted. They passed for entirely the wrong reason. Only the two ACCEPT cases
exposed it.

A component whose job is to say "no" will hide a total failure behind a green refuse-suite.
**Always test the happy path of a gate.** Fail-closed is not the same as correct.

---

## 2026-07-13 — The ledger cannot live where the plugin runs

**Rule:** the ledger of record is `${FORGE_LEDGER:-~/.claude/forge/IDEAS.md}`, resolved at every
call site by `${CLAUDE_PLUGIN_ROOT}/scripts/init-ledger.sh`. Never a relative path, and never a
path under `${CLAUDE_PLUGIN_ROOT}`.

**Why:** the plugin executes from `~/.claude/plugins/cache/claude-kit/forge/<version>/`, and
`sync.sh` destroys and recreates that directory on every edit. A skill told to append to a
relative `forge/IDEAS.md` would write into the cache, and the ledger would vanish at the next
sync — silently, and only for the rows added since the last one.

**The general rule:** mutable user state must never live inside a plugin's own directory.
Plugins are cattle; the ledger is the whole herd's pedigree.

**Superseded 2026-07-13 (same day):** the first version of this rule was
`~/dev/claude-kit/forge/IDEAS.md`, hardcoded absolutely in every skill. That fixed the vanishing
ledger and *caused* the bug in the next entry — it is the correct answer to "where does MY ledger
live" and the wrong answer to "where does A ledger live." `$HOME`-relative per-user state is the
version that is both durable and not mine.

---

## 2026-07-13 — Measure "after" by ancestry, not by wall-clock time

**Rule:** "commits after X" means `git rev-list <sha>..HEAD`, not `git log --since=<timestamp>`.

**Why:** git timestamps have 1-second granularity. `rework.sh` was specified with
`--since="@$((ts + 1))"`, and the test commits four times in rapid succession — measured, all
four land in the **same second**. The timestamp filter therefore counted **0** reworks for a
ticket that had **2**.

**The trap:** this would have failed `test_rework.sh`, and the plan's own rule ("if this test
cannot be made to pass, metric 2 is CUT from the design") would have deleted a perfectly good
metric because of clock granularity. A false negative in a *test* can quietly amputate a feature.

Ancestry is the right question anyway — it survives clock skew and rebases that rewrite dates.
And note which way the bug erred: it reported **zero rework**, the answer that flatters you.

---

## 2026-07-13 — A plugin folder is a SHIPPING UNIT, not a folder

**Rule:** a directory listed in `.claude-plugin/marketplace.json` is a promise to a stranger.
Everything inside it gets copied onto someone else's machine. Personal state and repo operations
live at the repo **root**, outside every plugin — the one place the marketplace never ships.

**Why:** `forge/` had accumulated four things that were never forge's: `IDEAS.md` (my idea
ledger), `learnings.md` (this file), `sync.sh` and `check-plugins.sh` (tooling for *my* plugin
cache). All four were copied verbatim into `~/.claude/plugins/cache/claude-kit/forge/0.1.0/`.
Anyone installing forge would have received my ideas and a script that force-refreshes their
cache against my `settings.snapshot.json`.

**The tell I already had and didn't read:** `settings.snapshot.json` was at root *because it was
mine*. The ledger and the learnings are equally mine and were one level too deep. When one file
of a kind is at root for a reason, check the others of that kind.

**And it wasn't only a leak — it was a bug.** `check-plugins.sh` climbed `$(dirname $0)/../..` to
find the snapshot. From `forge/scripts/` in the repo that lands on the repo root and works. From
the shipped copy it lands on `cache/claude-kit/forge/` and dies on a file that was never the
installer's. **Misplaced code works in the only context you test it in.** That is what makes
layering violations expensive: they are invisible from inside.

**The deeper error — three storage classes, only two of them modelled:**

| class | where | lifetime | whose |
|---|---|---|---|
| plugin payload | `${CLAUDE_PLUGIN_ROOT}` | dies on every `sync.sh` | shared, ephemeral |
| repo file | `~/dev/claude-kit/...` | durable | **mine** |
| per-user state | `${FORGE_LEDGER:-~/.claude/forge/}` | durable | **theirs** |

A ledger needs *durable and theirs*. Forge had no name for that class, so it collapsed the ledger
into "repo file" — which is why forge worked perfectly for me and not at all for anyone else.
Every gate shelled out to `~/dev/claude-kit/...`; on any other machine `/prd` fails at the first
line. **The kit had a public GitHub remote advertising a marketplace nobody could install.**

**The fix that makes both true at once:** gates resolve `$FORGE_LEDGER`, defaulting to
`~/.claude/forge/IDEAS.md`; I symlink that to the git-tracked repo file. Strangers get an empty
seeded ledger; my ideas stay in git. Per-user by default, git-tracked by exception.

---

## 2026-07-13 — Verify the fix your tooling advice is based on actually exists

**Rule:** before adopting a recommended tool or flag, confirm it exists **on your build**.

**Why:** a SOTA writeup advised that `/reload-plugins` refreshes plugins without a restart and
would retire `sync.sh`. Two experiments, ten minutes:

- `/reload-plugins` **does not exist** here — not in `claude --help`, not a command in any
  installed plugin. The advice cited a feature I don't have.
- `claude plugin update forge@claude-kit` at an unchanged version printed
  *"already at the latest version (0.1.0)"* and **did not copy the edit** — a marker planted in
  the repo never reached the cache. `sync.sh`'s uninstall+install **did** propagate it.

**So:** `sync.sh` is not redundant, it is load-bearing, and the confident recommendation to delete
it would have removed the only mechanism that works. Plausible advice about your own tools is
still a hypothesis. The marker-in-the-repo test cost ten minutes and settled it.

## 2026-07-13 — Ask "did we actually use this?" on a cycle, not only at audit time

`slidev` was vendored into this kit during the axiom rescue on a **prediction**: coursework was
coming, presentation authoring would be wanted, and the plugin was in the same fragile position as
axiom — alive only in a plugin cache, one `uninstall` from gone. The rescue was cheap and the
theory was reasonable. It was then never actually used.

So it sat: a third-party MIT fork vendored inside our repo, 48 files we did not write and could not
update (its upstream commit is unrecoverable — that was the entire warning of the `VENDORED.md`
that shipped beside it), loading its skills and agents into every session. **An unused tool is not
free while it idles.** It costs token budget on every load, it costs audit surface every time we
ask what this kit contains, and it costs maintenance attention the moment anyone wonders whether
the fork has drifted from upstream.

This is the **vercel prune of §5 of the design spec, one cycle later** — and the difference between
the two is the whole lesson. Vercel was cut at audit time on *predicted* irrelevance. Slidev
*survived* that same audit because its relevance was also predicted, merely predicted the other
way. Prediction is what let it in; only observation could get it out.

**So:** "do we actually use this?" is not an intake question, it is a recurring one. Asked once at
audit time it can only ever grade your forecasts; asked on a cycle, against observed use, it grades
reality. Re-ask it of **every** plugin in the kit — and nothing is exempt. `axiom` and `forge` are
fair game for precisely this question, and the day either cannot show its use is the day it gets
the same treatment slidev just got. The kit earns its size or it sheds it.

---
---
---

# General laws

Extracted from the specific entries above. These generalize past this project; the incidents
that produced them are only evidence.

## Law 1 — For any binary gate, the ACCEPT cases are the load-bearing tests. Write them first.

A gate that is completely broken will still **pass every refuse-test**, because broken usually
means broken-closed: an empty field, a failed parse, a missing row all read as "not permitted,"
which is precisely what a refuse-test asserts. The suite goes green while the gate rejects
everything, including everything valid.

`gate.sh` did exactly this: an awk bug wiped the ledger row's delimiters, every field came back
empty, the gate refused the universe — and **5 of 7 tests passed.** The two accept-cases were the
entire signal.

**So:** when a component's job is to say NO, the test that proves it works is the one where it
says YES. Fail-closed is not the same as correct, and a green refuse-suite is not evidence of
anything. Write the accept-case first, watch it fail, then build.

## Law 2 — Ask which way a measurement bug WOULD lean, before trusting a pleasant number.

`rework.sh`'s timestamp bug reported **zero rework**. Not a random wrong number — the *flattering*
one. And a flattering bug is the one that survives longest, because nothing about it prompts you to
look. You do not go hunting for the reason your metrics say you're doing great.

**This is failure mode D's mechanism in one sentence.** "Finished work isn't trusted" is not caused
by an absence of instruments; it is caused by instruments whose errors point toward comfort. An
instrument that flatters you is worse than no instrument, because no instrument at least leaves
you appropriately uncertain.

**So:** before believing a good measurement, ask what its failure mode would look like. If the
answer is "it would look like this," the number is worth nothing until you have tested the path
that produces it. Every metric in this kit gets a fixture with a KNOWN NON-ZERO answer
(`T-1 rework=2`), never only a known-zero one — a metric that can only be shown to report 0 has
not been shown to report anything.

## Law 3 — Code is only correct relative to where it RUNS. Test it from the context your users have.

`check-plugins.sh` climbed `../..` to find `settings.snapshot.json`. In the repo that resolves to
the repo root and works perfectly. In the shipped copy it resolves into the plugin cache and dies.
The script was never correct — it was correct *from where I always ran it*, and there was no test
that ran it from anywhere else.

This is the shape of every layering violation: **it is invisible from inside.** The repo is not a
neutral vantage point, it is the one context guaranteed to make your paths resolve. Same for
`forge`'s gates, which shelled out to `~/dev/claude-kit/...` and would have failed on the first
line of any other machine — while passing all 27 of my tests, because my tests ran on mine.

**So:** for anything that ships — a plugin, a package, a container — the load-bearing test is the
one run from a *foreign* root. `env HOME=$(mktemp -d)` is ten seconds and it found both bugs.
Ask not "do my tests pass" but "would they pass on a machine that isn't mine."

---

## 2026-07-15 — Check reach before writing accept-cases, when the tracer targets a second tool

The "port claude-kit to Codex skills" tracer (IDEAS.md row 9) wrote sharp accept-cases first,
per Law 1: implicit-trigger rate on a fresh Codex session, refusal-until-verified behavior,
an unrelated-prompt control. All three require actually driving Codex. Nobody checked, before
writing them, whether Codex was reachable from this machine. It wasn't — no `codex` binary, no
`~/.codex` auth, and `codex login` is an interactive OAuth flow that only a human can complete.
The tracer burned its timebox discovering this instead of testing the assumption it was aimed at.

The mechanical half (port `axiom-falsify` to `.agents/skills/axiom-falsify/SKILL.md`, description
verbatim, plant a grep-able marker line) went fine — 15 minutes, verified by grep. The empirical
half never ran a single trial. **Parked, not killed**: the riskiest assumption is still untested,
not falsified — "0 for 5 trigger rate" and "never got to try" are different outcomes and only one
of them is evidence.

**Rule:** when a tracer bullet's accept-cases require driving a *second* agentic tool or product
(a different CLI, another vendor's API, a second machine), the first kill gate is "can I reach the
system under test at all" — checked and answered *before* the accept-cases are written, not
discovered mid-timebox. This is a distinct gate from the domain kill criteria (trigger rate,
sandbox survival, whatever the idea is actually about): reach is infrastructure, the domain
criteria are the experiment. Collapsing them wastes the timebox on the wrong question.

**So:** for any tracer whose subject is "does X work under tool Y," open with `which <tool>` /
an auth check for Y, before drafting A1/A2/R1. If Y isn't reachable, that's not a finding about
the idea — it's a precondition, and it should PARK the tracer with a named unblock step, not
consume the box.

---

## 2026-07-15 — A grill that only interrogates the delta has not grilled — it has defended

**Confidence: provisional** (one observed instance; mechanism sound). **Not yet a skill edit — see promotion condition.**

**The problem:** the grill of IDEAS.md row #11 (split the ledger per-project) logged five weak
spots against the proposed change and **zero** against the incumbent single-ledger design. The
status quo's own cost — the attention tax of scanning unrelated rows on every load — was the
operator's *opening complaint*, and it never got scored. Caught by external review; the review's
other [MAJOR] finding ("the filter option was never offered") was itself refuted against the
transcript (it WAS on the ballot, then abandoned in the follow-up argument), so what survives is
precisely the asymmetry, in its narrower form: options were symmetric, the *argumentation* wasn't.

**Why this is Law 2 one level up:** the instrument (an adversarial grill) has a failure mode that
points toward comfort. For an existing system, the pleasant answer is always "no change needed" —
it costs no work and validates the current design. Anything that interrogates only deltas is
conservative *by construction*, regardless of how adversarial each individual objection sounds.
Five sharp objections to the change and none to the incumbent is not rigor; it is advocacy with
rigor's affect.

**Rule (candidate SYMMETRY RULE for grilling-a-spec):** for every failure mode logged against a
proposal, also log (a) its cheapest mitigation and that mitigation's cost, and (b) the
corresponding failure mode of the status quo. The status quo is an idea too; it does not get
grandfathered past the criteria.

**Deliberately NOT edited into the shared skill yet.** One incident is a prediction that this
generalizes, not an observation that it does (slidev precedent: machinery admitted on prediction
was removed on observation; ROUTER precedent: a plausible fix stays a note until a defect
demonstrates need). **Promotion condition:** the next grill that produces ≥3 objections to a
change with zero scored against the incumbent promotes this rule into
`forge/skills/grilling-a-spec/SKILL.md` — and the skill edit ships with a Law 1 accept-case:
a fixture grill with known asymmetry the rule must flag, plus a symmetric grill it must pass.

**So:** when reviewing any comparative judgment (grill, design review, referee report), count the
objections per side before trusting the verdict. N-to-zero is a smell independent of how good the
N objections are — and separately, when relaying a reviewer's finding onward, keep its epistemic
bucket honest: "the option was never offered" (refuted) and "the option was offered then
abandoned" (confirmed, narrower) are different claims, and only one of them was true here.

---

## Pipe-injection in ledger rows: positional field extraction over a delimiter the data can contain

**Confirmed bug (2026-07-15, gate-stress-test).** The gates parse ledger rows with `awk -F'|'` and
read columns by fixed position (Status = field 5, Loop = field 7). But `|` is the markdown-table
delimiter AND is allowed inside free-text cells. A pitch containing a pipe — e.g. `"Rust | Go
benchmark"`, which the `idea-ledger` skill will happily write verbatim (it only forbids pipes in
the Project tag, not the pitch) — shifts every column after it. Common outcome: a *false-refuse* (a
real `go` idea blocked). Dangerous outcome, reproduced: a crafted killed-idea row read as `go |
closed` and **passed the PRD gate** — the exact Law-1 accept-case failure the kit exists to prevent.

**Fixed in `gate.sh` only:** the gate now reads the header's column count live and REFUSES any row
whose column count differs (fail closed, and it survives new columns being appended). Regression-
checked against the real 10-column ledger + a new accept/reject fixture in `test_gate.sh`.

**Resolved (2026-07-15, item-1 audit).** The "one defect in four costumes" framing over-counted:
a *static* scan for the `awk -F'|'` idiom flags four scripts, but only the ones that read a
positional cell **without gating first** are actually reachable-vulnerable. Empirically (crafted
pipe-injected rows run against each script):

- `gate.sh` — guarded (column count vs. live header, fail closed). ✓
- `prd-gate.sh` and `handoff.sh` — **were never reachable-vulnerable.** Both call `gate.sh`
  *before* their own `$9` Scope read (prd-gate.sh:39, handoff.sh:40); the guard rejects the
  off-count row first, so the Scope read is never reached on a malformed row. Verified: a row
  crafted to read `go | closed | split` after a shift → REFUSE, not misroute. This transitive
  protection is now **locked by a characterization test** in each suite, so a future refactor that
  drops the `gate.sh` call re-opens the hole loudly.
- `view.sh` — **was genuinely vulnerable and is now fixed.** It never gates (it iterates all rows
  for display), so a pipe-shifted `cell(10)` read invented a phantom Project tag and dropped the
  row from its real project's view — the "silent row-dropping" its own header names as the nearest
  failure mode. Fix: classify by column count — `NF == hdr-1` is a LEGACY pre-Project row (kept as
  untagged; a pipe only ever ADDS columns so it can't forge this count), `NF != hdr` otherwise is
  malformed → surfaced in a visible `MALFORMED` bucket, never parsed positionally, never dropped.

**Lesson:** "contains the risky idiom" ≠ "is exploitable." A positional read is only dangerous if
it is reachable on an unguarded row; a script that composes a guarded gate first inherits the guard.
Audit for the reachable read, not the grep hit. The write-side belt (strip/forbid `|` in the pitch
in the idea-ledger skill) is still worth adding as defense-in-depth, but is no longer load-bearing.

---

## 2026-07-15 — A `${VAR:-default}` fallback whose default is an author path is false portability

**Confirmed (F1 audit).** Commit 6e15e9e ("Antigravity compatibility") replaced bare
`${CLAUDE_PLUGIN_ROOT}` with `${CLAUDE_PLUGIN_ROOT:-$HOME/dev/claude-kit/forge}` across ~16 shipped
files. The intent was portability; the effect was the opposite. `CLAUDE_PLUGIN_ROOT` is
**harness-provided** — Claude Code sets it, Antigravity does not (it exposes no workspace-root var,
and CWD-anchoring is fragile). So the fallback fires *precisely* under Antigravity, where it
resolves to the author's `$HOME/dev/claude-kit` — a path that exists on exactly one machine. On
anyone else's checkout it points at nothing and forge dies on the first line: the exact bug
`test_portable.sh`'s hardcode scanner exists to catch, now shipping *as* the portability fix. The
scanner and the fallback were two portability mechanisms fighting; the scanner was right.

**Fix:** a fallback default may never be an absolute author path. Two cases:
- **Executable call sites** (`commands/*.md` exec lines, `skills/*/SKILL.md` bash blocks): use
  `${CLAUDE_PLUGIN_ROOT:?forge: set CLAUDE_PLUGIN_ROOT …}`. `:?` fails **loud and non-zero** with
  the fix instruction when unset, instead of silently resolving to a wrong directory. Claude Code
  always sets the var, so the guard never fires there — behavior unchanged.
- **Prose / comments / help-text**: just `${CLAUDE_PLUGIN_ROOT}`, no default. (Watch for *escaped*
  occurrences — `gate.sh`'s echo had `\$HOME/dev/claude-kit` and slipped past a grep for the
  unescaped literal. Scan for `dev/claude-kit`, not the full expansion.)

Antigravity users export it once (documented in the README). **Lesson:** "fails predictably with a
fix message" beats "works on my laptop, silently wrong everywhere else." A comforting default that
only the author's environment satisfies is a lie the test suite should — and here did — reject.

---

## 2026-07-15 | data | Filtered views beat physical sharding for flat-file stores

**Domain**: `data`
**Confidence**: `validated`
**Related Skills**: `none`

### The Problem
When scanning a single `IDEAS.md` ledger across multiple projects, visual clutter caused friction. The initial proposal was to physically split the file into per-project ledgers.

### The Resolution
Keep a single physical file, append a `Project` tag column, and use a filtered view (`forge ls <project>`) for daily work.

### The Reasoning
Physical separation introduces structural risks: silent env-var misrouting, non-unique IDs across files, and loss of a single comparison set for gates. The actual pain point was visual clutter, not data storage limits. A filtered view solves the visual problem while keeping the single-file invariants and gate mechanisms intact.

### The Generalized Rule
> **A filtered view is structurally safer than physically sharding a flat-file data store. Solve visual friction in the view layer, not the storage layer.**

### The Artifact
```bash
# E.g., adding a tag column and using grep for the view
grep "| project-name |" IDEAS.md
```

### Constraints Imposed
- Gates and core scripts must continue to read the full unified file.

### Open Questions
- None.

---

## 2026-07-15 | pipeline | Heuristic checks are rejection filters, not validators

**Domain**: `pipeline`
**Confidence**: `validated`
**Related Skills**: `axiom-falsify`

### The Problem
The artifact gate checked if research contained citations (matching a regex). A fabricated citation `src/ghost.py:999` passed this syntactic check, creating false confidence in a hallucinated artifact. We needed to check if the file/line actually resolved.

### The Resolution
Implement resolution as a strict REJECTION filter: if a repo-relative cite points at nothing, refuse the artifact. However, deliberately decline to bless an artifact as "true" just because its cites resolve.

### The Reasoning
It is easy to verify that a file/line doesn't exist (a fabrication). It is impossible via grep to verify that the text at a real file/line actually supports the artifact's semantic claim. Blessing an artifact because its cites resolve manufactures false trust. It is safer to use the check only to catch obvious fabrications (fail closed).

### The Generalized Rule
> **Automated heuristic checks should be designed as rejection filters, not validators. They can prove something is fabricated, but cannot prove it is true.**

### The Artifact
```bash
# check-artifact.sh snippet
if [ ! -f "$ROOT/$cpath" ]; then
  bad_cites="$bad_cites $cite (no such file)"
fi
# Refuse if bad_cites is non-empty. Never explicitly print "cites are verified true."
```

### Constraints Imposed
- Checkers must output "REFUSE: reason" on failure, but should avoid language like "VERIFIED" on success when they only checked syntax.

### Open Questions
- None.

---

## 2026-07-15 | strategy | Cross-harness persistence lives in the file substrate, not an inter-harness wire

**Domain**: `strategy`
**Confidence**: `validated`
**Related Skills**: `forge:handoff`, `forge:grilling-a-spec`

### The Problem
The north star: forge should persist across harnesses, agents, and repositories — a Codex, Antigravity, or local-LLM user as strongly integrated as a Claude user. Three consecutive ideas (IDEAS.md #15 programmatic Antigravity handoff, #16 bolt-on ralph execution engine, #17 auto re-poking loop) all attacked this by trying to AUTOMATE TRANSPORT between harnesses — driving work from one tool into another and back.

### The Resolution
Abandon automated inter-harness transport as a category error; merge #15/#16/#17 into one killed idea (#15). "Persist across harnesses" decomposes into three separable problems: (1) portable logic — re-express skills/gates in each harness's native trigger format; (2) portable state — the ledger, PRDs, and artifacts, already harness-neutral markdown + POSIX bash; (3) automated transport between harnesses — the mirage. Problems 1+2 deliver the vision; 3 is unnecessary.

### The Reasoning
Harnesses do not expose drivable surfaces to each other. The F1 audit found Antigravity exposes only `ANTIGRAVITY_AGENT` / `ANTIGRAVITY_TRAJECTORY_ID` / `ANTIGRAVITY_EDITOR_APP_ROOT` to the shell — no headless entrypoint, no scriptable run-brief-then-signal. With no substrate to invoke there is no bridge to build and nothing to re-poke. But the repo crosses the airgap for free: any agent in any harness can open the repo, read the ledger's stage/state, and continue. The files ARE the persistence layer; the human (or git) is the transport. The handoff is a CONVENTION, not a wire.

### The Generalized Rule
> **When state already lives in harness-neutral files, cross-tool persistence comes from making the state portable and re-expressing invocation per tool — NOT from wiring the tools together. Don't build a bridge across an airgap the files already cross.**

### The Artifact
The ledger + markdown artifacts + POSIX bash gates, resolved OUTSIDE any single plugin (`init-ledger.sh`), readable and runnable from any harness. Native invocation ports (per-harness skill/command wrappers) remain the open work — see IDEAS.md #9.

### Constraints Imposed
- Gates and state stay POSIX-bash + plain markdown; no Claude-only constructs in the substrate layer.
- Auto-triggering of skills does not port uniformly; harnesses without implicit skill-firing fall back to explicit commands (#9's open risk).

### Open Questions
- REVIVAL CONDITION: this reverses if a user has a configuration enabling DIRECT communication between harnesses — a harness with a headless CLI/API, an MCP bridge, or a shared orchestrator. Given such a surface, automated transport becomes a real substrate and #15/#17 return to the table. The kill is conditional on today's harness isolation, not permanent.

---

## 2026-07-22 | data | Terminal ledger cells are a density budget, not a diary

**Domain**: `data`
**Confidence**: `validated`
**Related Skills**: `forge:tracer-bullet`, `forge:idea-ledger`

### The Problem
Every forge stage reloads `IDEAS.md`. Terminal rows (killed/parked/shipped) kept multi-paragraph grill/tracer transcripts in Verdict/Why — row #10 alone was ~2300 characters of process narrative. Active stages paid that tax forever.

### The Resolution
Condense terminal Verdict/Why to one dense structured line (`[Assumption] [Verdict] [Revive] [Audience]`), keep load-bearing handles, archive generalizable insight in `learnings.md`. Write-side: forbid `|` in free-text cells (pipe-injection defense-in-depth); density rule lives in tracer-bullet + IDEAS template header.

### The Reasoning
The riskiest assumption of idea #10 held: compressed reasons retain stop/revive power. What does *not* retain power is session diary prose after the decision is closed — it only costs tokens on every future load. Gates never read field 8, so compression is safe for mechanics; the constraint is operator recall, not parsing.

### The Generalized Rule
> **Append-only logs that are re-read on every command need a density budget for terminal records. Keep handles; delete narrative scaffolding once the decision is closed.**

### The Artifact
- `forge/skills/tracer-bullet/SKILL.md` — Density rule section
- `forge/skills/idea-ledger/SKILL.md` — pitch pipe-strip
- IDEAS.md rows #9–#22 condensed; #10 shipped

### Constraints Imposed
- Do not delete killed/parked rows; condense them.
- Do not put `|` in Pitch, Verdict/Why, or Loop free text.

### Open Questions
- None.
