# learnings.md

Append-only. `axiom-compounder` writes here. Every entry is a rule paid for with debugging time.

---

## 2026-07-13 — A directory-source plugin is a COPY, not a live mount

**Rule:** After editing anything under `~/dev/claude-kit/`, run `forge/scripts/sync.sh`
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

**Guard:** `forge/scripts/check-plugins.sh` diffs reality against intent and prints the fix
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

**Rule:** `IDEAS.md` of record is `~/dev/claude-kit/forge/IDEAS.md` — the git-tracked repo path,
stated absolutely in every skill that writes to it.

**Why:** the plugin executes from `~/.claude/plugins/cache/claude-kit/forge/<version>/`, and
`sync.sh` destroys and recreates that directory on every edit. A skill told to append to a
relative `forge/IDEAS.md` would write into the cache, and the ledger would vanish at the next
sync — silently, and only for the rows added since the last one.

**The general rule:** mutable user state must never live inside a plugin's own directory.
Plugins are cattle; the ledger is the whole herd's pedigree.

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
