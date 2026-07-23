# field-kit

A local Claude Code marketplace holding two plugins:

| Plugin | What it does |
|---|---|
| **forge** (`forge@field-kit`) | Conducts an idea from first thought to shipped code, through gates that mechanically refuse to let you skip steps. |
| **rigor** (`rigor@field-kit`) | Mathematical rigor for ML research: formalization gates, falsification, socratic interrogation, ablation discipline. Skills still named `axiom-*` (e.g. `axiom-falsify`); they live under the `axiom/` directory on disk. |

---

# forge — the short version

**forge exists to cure two failure modes, and it is designed around them. If you use it for
anything else it will feel like bureaucracy.**

- **A — ideas die before the first line.** Not laziness; analysis paralysis. Once started, you
  finish. So everything before the kill gate is deliberately *cheap* — a heavyweight front end
  (research → PRD → Kanban before any code) is a procrastination engine for someone whose failure
  mode is not starting.
- **D — finished work isn't trusted.** No instrument for whether the output is good. So: contract
  tests written at ticket time, never by the agent that implements them; validators that never saw
  the implementation.

## It's Tuesday and you had an idea

```
/idea a tool that diffs two ML training runs
```

That's it. Under 60 seconds, one row in the ledger, and **forge will not offer to research it.**
Logging is not starting. Go back to what you were doing.

## You want to actually build one

```
/forge:ls [tag]     # Project-scoped view of the ledger. Shows tag counts, or filters by tag.
/grill   IDEA-3     # 30–45 min. Produces: the falsifiable riskiest assumption + a named audience. Then stops.
/tracer  IDEA-3     # Hard timebox. Produces: GO / KILL / PARK, backed by evidence. Not a prototype — a DECISION.
                    #   On GO it also sets Scope: solo or split.
/handoff IDEA-3     # OPTIONAL. Only if Scope=split. Emits a brief for Antigravity/Gemini.
/prd     IDEA-3     # REFUSES unless the tracer said go — and, if split, unless the research is real.
```

The order is enforced, not suggested. `/prd` shells out to `forge/scripts/gate.sh` and **exits
before writing a word** if the ledger doesn't say `go`. There is no override flag. That is the
entire design:

> A gate that relies on discipline is decoration.

**Free spending starts at GO, not before.** Be ruthless upstream of the tracer, lavish after it.
See `forge/ROUTER.md` for which stage runs on which harness and model.

## How to read the verdict — this is the part people get wrong

- **If your first three ideas all get GO, that is evidence against the gate, not for the ideas.**
  Tighten the criteria. An 80% mortality rate is the design working.
- **A KILL on an idea you were lukewarm about proves nothing.** The gate is only tested by an idea
  you actually want to build. When that one comes back KILL and it stings — that's the only day it
  ever proves it works.
- `killed` **requires a reason.** The reason is the compounding asset: it's how you stop having the
  same bad idea twice. `parked` is the coward's `killed`; a ledger full of parks is a ledger that
  isn't working.

## Do you need Antigravity/Gemini for this one? Usually: no.

`solo` is the **default** and it is not a lesser answer. The handoff costs you a new IDE, context
re-established from zero, and an artifact read back — on a small project that exceeds anything it
saves, and doing it anyway is ceremony.

The tracer sets `Scope`, because that's the moment you're best-informed about the project's real
size — and informed by evidence instead of enthusiasm.

> **The test, in one line: is there work here that is high in tokens and low in judgment?**
> If yes, `split`. **If you have to argue for it, the answer is `solo`.**

`split` sends only stages 3 (aim), 5 (research), and 8 (boilerplate, against contract tests it
did not write) to the cheap harness. The grill, the tracer verdict, the PRD, and the review
**never** go there — those are leverage stages, and a cheaper model on them is a false economy.

Note what protects you: Antigravity has **none** of your skills — no `axiom-defend`, no
`axiom-falsify`, no gates. So its output only ever re-enters through something that *does* have
teeth. Research lands in front of `check-artifact.sh`, and implementation lands in front of a
contract test it didn't author. **You never have to trust the cheap harness — only to make sure
its output lands in front of something that checks it.**

And the check is not a formality. The failure you won't catch isn't bad research; it's
research-*shaped* emptiness — the template back with its `<placeholders>` intact, or four lines of
confident nothing. It reads fine when you skim it. Then the PRD gets built on it.

### Running forge under Antigravity: export `CLAUDE_PLUGIN_ROOT`

Forge's gates shell out through `$CLAUDE_PLUGIN_ROOT`. **Claude Code sets that variable for you**;
Antigravity does not (it exposes no workspace-root handle, and anchoring to the agent's CWD is
fragile). So before running any forge command under Antigravity, export it to your checkout:

```bash
export CLAUDE_PLUGIN_ROOT="/path/to/your/claude-kit/forge"
```

The scripts **fail loudly with this instruction** if it's unset — they will never silently resolve
to some other machine's path. (An earlier `:-$HOME/dev/claude-kit/forge` fallback did exactly that,
which only ever worked on the author's laptop; it's gone.)

## The ledger

Append-only, and it lives **outside the plugin**. The gates resolve it through
`forge/scripts/init-ledger.sh`, which seeds it on first use:

```
$FORGE_LEDGER              if set
~/.claude/forge/IDEAS.md   otherwise
```

It cannot live inside `forge/` — the plugin executes from a copy in `~/.claude/plugins/cache/`
that `sync.sh` destroys on every edit, so a row written there is a row you lose. It equally cannot
be hardcoded to this repo, or forge only works on the machine that wrote it.

**On this machine** the default path is a symlink into the repo, so the ledger is git-tracked
exactly as before:

```bash
mkdir -p ~/.claude/forge
ln -s ~/dev/claude-kit/IDEAS.md ~/.claude/forge/IDEAS.md
```

Per-user by default, git-tracked by exception. Anyone else installing forge gets their own empty
ledger, seeded from `forge/templates/IDEAS.template.md`.

Status vocabulary is a contract (`gate.sh` parses it):
`logged` → `grilled` → `tracer` → `go` | `killed` | `parked` → `building` → `shipped`

The ledger has 10 columns. The final column (field 10) is **Project**, which holds comma-separated kebab-case tags. This enables project-scoped views (`/forge:ls [tag]`) so working in one project doesn't surface another project's ideas. Legacy/untagged rows surface in every view.

---

# Maintenance — read this before debugging anything

## A skill won't fire

Run this **first**, before you touch a single skill description:

```bash
bash scripts/check-plugins.sh
```

Plugin state has **two sources of truth** and they diverge silently in *both* directions:

| | file | how it breaks |
|---|---|---|
| **Intent** | `~/.claude/settings.json` | *enabled but never installed* — the flag points at a plugin the runtime never heard of, and **zero skills load. No restart fixes it.** |
| **Reality** | `~/.claude/plugins/installed_plugins.json` | *flipped underneath you* — a plugin quietly goes `false` |

Both of these happened while building this kit. The script diffs them and prints the fix command.

## You edited a skill and nothing changed

```bash
bash scripts/sync.sh          # or: sync.sh forge
```

The plugin runs from a **version-keyed copy**, not a live mount. `claude plugin update` compares
version *numbers*, not file *contents* — it will cheerfully report "already at the latest version"
while serving you the stale file. A stale cache is indistinguishable from a skill whose description
won't trigger, and you will debug the description for an hour. The file on disk was right the whole
time.

## Setting this up on a new machine

Restoring `settings.snapshot.json` is **not sufficient** — it records *intent*, and intent is
exactly what doesn't materialize on its own.

**Local authoring machine** (this checkout; marketplace name is `field-kit` from
`.claude-plugin/marketplace.json`, even if the folder is still named `claude-kit`):

```bash
claude plugin marketplace add /Users/berkcalisir/dev/claude-kit   # directory source; path may still be named claude-kit
claude plugin install forge@field-kit
claude plugin install rigor@field-kit
bash scripts/check-plugins.sh            # confirm reality matches intent
```

**GitHub / second machine** (when public — use the remote that exists; marketplace **name** after
add is `field-kit`, not the GitHub repo folder name):

```bash
claude plugin marketplace add AgricolaC/claude-kit   # or whatever remote owns marketplace.json
claude plugin install forge@field-kit
claude plugin install rigor@field-kit
bash scripts/check-plugins.sh
```

**Use the GitHub source on a second machine, not `~/dev/claude-kit`.** The local-directory
registration on *this* machine is deliberate: it's the authoring loop, and it's what lets
`sync.sh` push an edit into the cache without a commit→push→update round trip. A machine that
only *consumes* the kit has no such need and should track the remote.

Skill names remain `axiom-*` under plugin `rigor` (e.g. `/axiom-falsify`); install id is
`rigor@field-kit`.

If you also want the ledger git-tracked on that machine, clone the repo and symlink it (see
**The ledger**). Otherwise forge just seeds a fresh one and works.

> ⚠️ `claude plugin uninstall` resolves by **bare name**, not by marketplace. Prefer fully-qualified
> ids (`uninstall rigor@field-kit`, `uninstall forge@field-kit`). With two plugins of the same bare
> name, a bare uninstall can remove the wrong one and still report success. Always verify
> `installed_plugins.json` afterward.

## Grok (native field-kit)

Grok may **hitchhike** forge/rigor from `~/.claude/plugins/cache` when Claude plugins
exist on the same machine. That is **not** the supported install. Cold Grok (no Claude)
needs a native install from this repo.

```bash
# from the repo root (private clone)
bash scripts/install-grok.sh
export PATH="$PATH:$(pwd)/forge/bin"   # explicit floor: forge ls | grill | prd | ...
bash scripts/check-grok.sh             # must exit 0 — kit skills under ~/.grok, not ~/.claude
```

`install-grok.sh` runs `grok plugin install` for `./forge` and `./axiom` (plugin id **rigor**),
then disables **only** Claude-path `forge`/`rigor` in `~/.grok/config.toml` so dual-harness
boxes do not load two kit sources. Other Claude hitchhikes (e.g. superpowers) are left alone.

After pulling skill/command edits, re-run `bash scripts/install-grok.sh` (Grok installs a copy).
Also re-run after Claude kit cache moves (e.g. `sync.sh` / version bump): dual-box hygiene keys
are path-shaped and go stale if the Claude cache path changes.

**Reverse hygiene (unsupported hitchhike back):** edit `~/.grok/config.toml` and remove only the
`forge`/`rigor` entries under `[plugins].disabled` that point at Claude paths (or bare `forge` /
`rigor` if those were added on a hitchhike-only machine). Leave other `disabled` entries (and
superpowers, etc.) alone. Then restart Grok / open a new session. Supported path remains native
install + `check-grok.sh` exit 0.

Ledger path is unchanged (`forge/scripts/init-ledger.sh` → `~/.claude/forge/IDEAS.md` by default).

## Tests

```bash
bash forge/scripts/test_all.sh
```

| Suite | Guards |
|---|---|
| `test_gate` | the Prime Rule + criterion 6 |
| `test_prd_gate` | the above, plus: a `split` idea's research must be real |
| `test_handoff` | tri-state routing — split / solo / refuse |
| `test_artifact` | research-shaped emptiness from the cheap harness |
| `test_rework` | metric 2 is computable |
| `test_view` | project-scoped ledger filters (no silent row dropping, untagged rows surface) |
| `test_portable` | foreign-root / env-var resolution logic |
| `test_dispatch` | harness-neutral `forge <verb>` dispatcher |

**The gates are the product.** If a suite is red, the kit is not "mostly working" — it is a set of
suggestions, and you already have plenty of those.

---

# The two laws

From `learnings.md`, which is worth reading in full before you write any gate or metric.

**1. For any binary gate, the ACCEPT cases are the load-bearing tests. Write them first.**
A broken gate usually breaks *closed* — so it passes every refuse-test while rejecting the entire
universe. `gate.sh` did exactly this, and **5 of 7 tests still passed.** The two accept-cases were
the only signal. Fail-closed is not the same as correct.

**2. Ask which way a measurement bug WOULD lean, before trusting a pleasant number.**
`rework.sh`'s first bug reported *zero rework* — the flattering answer. A flattering bug survives
longest, because nothing motivates you to hunt it. **That is failure mode D's mechanism in one
sentence.** An instrument that flatters you is worse than no instrument; no instrument at least
leaves you appropriately uncertain.

Consequence, baked into this kit: every metric gets a fixture with a known **non-zero** answer.
A metric that has only been shown to report `0` has not been shown to report anything.
