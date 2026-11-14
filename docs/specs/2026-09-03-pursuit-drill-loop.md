# Spec: Pursuit Drill Loop

**Status:** ready for implementation
**Date:** 2026-09-03
**Surface:** `vault` plugin — `plugins/vault/scripts/`, `plugins/vault/skills/pursuit-*`
**Evidence:** `docs/research/` (learning-science citations), tracer verdict in session scratch

---

## 1. Problem

The `vault` plugin's pursuit pipeline (`pursuit-onboard` → `pursuit-decompose` → `pursuit-grill`)
implements retrieval practice and nothing else. It has no time dimension, no interleaving, and
no record of what has been attempted. Three consequences, each traceable to a specific line:

- `Error Ledger.md` graduates a trap at "3 consecutive unassisted clean solutions" with no
  requirement that those reps be separated in time. Three reps in one sitting is massed
  practice, which produces fluency without retention — the exact trap `meta/skills/teach/SKILL.md`
  names and the pursuit pipeline ignores.
- `pursuit-grill` selects one active trap and drills it. That is blocked practice. Interleaved
  practice scores 61% against blocked practice's 38% on a delayed test (d = 0.83) in the only
  large randomized classroom trial of the question (Rohrer, Dedrick, Hartwig & Cheung 2020,
  *J. Educational Psychology* 112(1):40–52).
- Nothing records confidence, so the ledger's own `TR-01` rule ("if confidence < 75%, leave
  blank") is uncalibrated and untrainable, and high-confidence errors — the cheapest class to
  correct (hypercorrection effect, Butterfield & Metcalfe) — are indistinguishable from the rest.

A tracer spike against the real onboarding path found one blocking defect (§7.1) and confirmed
the extraction substrate is sound: a real PoliTO syllabus yielded CFU breakdown, exam duration,
question types, and full scoring thresholds.

## 2. Goal

Give the pursuit pipeline a durable record of attempts, and derive scheduling, ranking, and
status from that record.

## 3. Non-goals

- Recognition/classification drilling (Kellman-style perceptual learning modules). Deferred
  until attempt data exists to build on.
- Any change to `pursuit-decompose`'s card format or the 5-part framework.
- Cross-pursuit scheduling. Each pursuit is self-contained.
- A GUI, dashboard, or web surface. The surfaces are a CLI subcommand and a generated markdown file.

## 4. Invariants

These hold for every version of this feature. Each is stated as a property the system has.

1. **The attempt log is append-only.** Writing a record adds a line. A correction adds a new
   line carrying `supersedes` naming the timestamp it replaces.
2. **Status is derived.** `ACTIVE`, `IN DRILL`, and `INOCULATED` are computed from the log on
   read. No file stores them as authored state.
3. **Every number the system prints is a count, a date, or an interval computed from the log.**
   Counts of attempts, dates of attempts, days until a horizon, days overdue.
4. **`Error Ledger.md` is generated.** It carries a header naming it as generated output, and
   regenerating it from the log reproduces it byte-for-byte.
5. **A rep counts toward graduation only when it is separated in time.** Consecutive clean reps
   graduate a trap when each occurred at least `MIN_REP_GAP_DAYS` after the previously counted
   rep. Reps inside that window are recorded and reported, and do not advance the count.
6. **Confidence is captured before the answer is evaluated.** A record without a confidence
   value is a record of an attempt whose confidence was not asked for; it is valid and it is
   excluded from calibration reporting.
7. **The log survives a corrupt line.** A line that does not parse is reported by position and
   skipped. Sync conflicts between devices are expected and must not make the log unreadable.

### 4.1 Scope of assertion

The system reports evidence about attempts. Claims about what a person knows are outside what
this data supports, so the vocabulary is limited to three states, each defined by a file or log
fact:

| State | Defined by |
|---|---|
| `TESTED` | The item appears in `attempts.jsonl` |
| `ENCODED` | A card file exists for the item; no attempt recorded |
| `UNCOVERED` | The item appears in the syllabus list; no card file exists |

## 5. Data

### 5.1 `attempts.jsonl`

Location: `<pursuit_root>/attempts.jsonl`, beside `PURSUIT.md`.

The filename carries no leading dot. Obsidian Sync excludes dotfiles by default, and this file
must reach every device the person drills on. A `.jsonl` extension keeps it out of the note
graph, because Obsidian treats only `.md` as notes.

One JSON object per line, newline-terminated:

```json
{"ts":"2026-09-03T14:22:05Z","item":"TR-07","kind":"execution","confidence":0.85,"outcome":"fail","assist":0}
{"ts":"2026-09-06T18:02:41Z","item":"TR-07","kind":"execution","confidence":0.60,"outcome":"pass","assist":0}
{"ts":"2026-09-06T18:04:00Z","item":"TR-07","kind":"execution","confidence":0.60,"outcome":"pass","assist":0,"supersedes":"2026-09-06T18:02:41Z"}
```

| Field | Type | Meaning |
|---|---|---|
| `ts` | string | ISO 8601 UTC, second precision, `Z` suffix. Record identity. |
| `item` | string | Trap code (`TR-07`) or card identifier. |
| `kind` | string | `execution` or `classify`. |
| `confidence` | float or absent | 0.0–1.0, captured before evaluation. |
| `outcome` | string | `pass`, `fail`, or `partial`. |
| `assist` | int | 0 unassisted, 1 probe given, 2 hint given, 3 solution shown. |
| `supersedes` | string or absent | The `ts` of the record this one replaces. |

### 5.2 `PURSUIT.md` frontmatter

The scheduler reads one field:

```yaml
target-date: "2026-11-12"   # or absent
```

Absent is a supported and common case (thesis, open-ended interview prep).

## 6. Behavior

### 6.1 Horizon regimes

`days_left` is the whole-day count from today to `target-date`. It selects a regime:

| `days_left` | Regime | Review gap | First-exposure material | Seen material | Solution timing |
|---|---|---|---|---|---|
| absent | `open` | ladder: 1, 3, 7, 21, 45 days | interleaved | interleaved | attempt first |
| `<= 0` | `expired` | none computed | — | — | — |
| `1..14` | `sprint` | `max(1, round(0.15 × days_left))` | blocked | interleaved | worked example first |
| `> 14` | `campaign` | `round(0.15 × days_left)` | interleaved | interleaved | attempt first |

The 0.15 fraction comes from Cepeda, Vul, Rohrer, Wixted & Pashler (2008), *Psychological
Science*: the optimal inter-study gap is roughly 10–20% of the retention interval for horizons
of a few weeks. Recomputing each session compresses intervals automatically as the date nears.

`expired` is a distinct state, not a small number. The system reports that the horizon has
passed and computes no intervals.

The `sprint` regime's split — blocked for first exposure, interleaved for seen material —
reflects that interleaving depresses acquisition while improving retention. Material not yet
encoded is encoded in a block; material with at least one attempt is interleaved.

The `sprint` regime shows the worked solution before the attempt. Problem-solving before
instruction wins at g = 0.36 over 53 studies (Sinha & Kapur 2021, *Review of Educational
Research* 91(5):761–798), and it costs time that a two-week horizon does not have.

### 6.2 Ranking

The scheduler advises; the person chooses. `drill rank` returns an ordered list and never
blocks a different choice.

Sort key, descending:

1. **Days overdue** — `today - (last_attempt_date + gap)`. Never-attempted items sort as
   maximally overdue.
2. **Hypercorrection weight** — an item whose most recent record is `outcome: fail` with
   `confidence >= 0.7` sorts above an equally overdue item without that property. High-confidence
   errors are corrected more readily after feedback than low-confidence ones.
3. **Item identifier**, ascending, so ordering is stable across runs.

After sorting, an interleave pass reorders so that no two adjacent entries share a `mechanism`
group, when the regime calls for interleaving and the constraint is satisfiable. When it cannot
be satisfied, the list is returned sorted and the response says the constraint was relaxed.

### 6.3 Graduation

For one item, walk its records oldest to newest, skipping superseded ones. A record counts as a
clean rep when `outcome == "pass"` and `assist == 0` and its date is at least `MIN_REP_GAP_DAYS`
after the last counted rep. Any `fail` resets the count to zero.

`MIN_REP_GAP_DAYS = 1`.

| Clean reps | Status |
|---|---|
| 0, and at least one record | `IN DRILL` |
| 0, and no records | `ACTIVE` |
| 1–2 | `IN DRILL` |
| 3 or more | `INOCULATED` |

An `INOCULATED` item whose next review date has passed returns to `IN DRILL`. High-confidence
errors return at longer delays even after hypercorrection, so graduation is not permanent.

## 7. Defects this spec repairs

### 7.1 Eager vault resolution in `cmd_ingest` (blocking, tracer-proven)

`vault_cli.py`'s ingest command resolves the vault root on entry:

```python
vault_root = Path(args.vault).resolve() if args.vault else find_vault_root()
```

`find_vault_root()` calls `sys.exit(1)` when no `.obsidian` or `.understory` is found. The value
is consumed only when `--output-dir` is absent (to derive a default staging path) or when
auto-indexing runs. Every pursuit skill passes `--output-dir` and stages outside any vault, so
the process exits on a value it would never have used.

Observed: `python3 plugins/vault/scripts/vault_cli.py ingest "<pdf>" -o "<dir>/staging"` exits 1
with `Error: No Obsidian vault root (.obsidian or .understory) detected.` The same command with
`--vault` added exits 0 and extracts correctly.

Repair: resolve the vault at the two sites that consume it.

### 7.2 Path convention

Skills invoke `python3 plugins/vault/scripts/vault_cli.py`, a repo-root-relative path, while
operating on directories outside the repo. `visual-intuition` uses `python3 scripts/render_3b1b.py`,
a third convention. The repo's own `plugins/meta/skills/plugin-review/scripts/hook-linter.sh`
lints for exactly this class.

Repair: `${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py` in every vault skill.

## 8. Acceptance

- An attempt written through the CLI appears as one line in `attempts.jsonl`, and the file's
  prior content is byte-identical.
- Three clean reps on the same calendar day leave an item `IN DRILL`.
- Three clean reps on three separate days move an item to `INOCULATED`.
- A log containing one malformed line reports that line's position and derives status from the rest.
- `drill rank` on a pursuit with a `target-date` 10 days out returns the `sprint` regime.
- `drill rank` on a pursuit with no `target-date` returns the `open` regime and the fixed ladder.
- `drill rank` on a pursuit whose `target-date` has passed reports `expired` and computes no intervals.
- Regenerating `Error Ledger.md` twice from an unchanged log produces identical bytes.
- `vault_cli.py ingest <pdf> -o <dir>` exits 0 from a directory that is not inside a vault.

## 9. Deferred

Coverage map (§4.1's three states as a rendered view), the `syllabus-ref` frontmatter field
authored at the `pursuit-decompose` confirmation gate, `classify` mode, and rewiring
`pursuit-grill` to call the CLI. Each depends on this spec's log existing first.
