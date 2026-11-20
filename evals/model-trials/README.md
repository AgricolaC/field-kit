# Model trials

`trial` records how each model and effort level does on learning tasks while the vault is in normal use. It fills the Evidence column of the learning-task table in [`model-tiers.md`](../../plugins/core/skills/flow/references/model-tiers.md#learning-tasks).

No batch run is needed. A session that is already grading, checking a draft or tutoring answers one extra item, and errors found in real work are logged as they turn up.

## Two kinds of evidence

| Kind | What it is | How it is scored |
|---|---|---|
| Canary | A planted-error item with a known key, answered inside a real session of the same task | Mechanically, against the key |
| Natural | An error found in real work, by a checker model or by the operator | Recorded as reported |

Normal use alone cannot produce the first kind. Without a known answer, the log holds only the errors someone noticed, and the silent ones are the ones that matter.

## Canary tasks

| Task | The model is given | It reports |
|---|---|---|
| `grading` | A derivation in numbered steps | The first invalid step, or 0 |
| `source-check` | A source excerpt and numbered claims | The first claim the source contradicts, or 0 |
| `misconception` | A learner's summary in numbered statements | The first false statement, or 0 |

Some items are clean, with key 0. They measure false alarms.

## Commands

```bash
trial next   --task grading --model claude-opus-5-5 --effort medium
trial submit g1 --pick 4 --model claude-opus-5-5 --effort medium
trial grade
trial answer g1 --pick 4 --model claude-opus-5-5 --effort medium
trial note   --task formulate --model claude-opus-5-5 --effort medium \
             --outcome checker-caught --checker gemini-4-hydrogen --detail "wrong eigenvalue claim"
trial report
```

- `next` prints one item and writes nothing. It prints `none due` when a canary for that task already ran today; `--force` overrides.
- `next` picks the item this model and effort have answered least often.
- `submit` appends an unscored pick to `pending.jsonl` without opening `keys.json` (safe inside a sandbox where `keys.json` is unreadable).
- `grade` is the operator-side command that scores ungraded `pending.jsonl` entries against `keys.json` and appends them to `trials.jsonl` idempotently.
- `answer` scores immediately as `hit`, `wrong-step`, `miss`, `clean-pass` or `false-alarm`, and appends one line to the log (outside the sandbox).
- `note` takes `checker-caught`, `checker-false-alarm`, `operator-caught` or `clean`.
- `report` prints counts per task, model and effort. A cell with fewer than 10 planted trials is marked as not yet evidence.

Pass `--effort unknown` when the session cannot see its own effort level.

## Where things live

The vault owns the data, under `.understory/experiments/model-trials/`:

| File | Holds |
|---|---|
| `items.json` | Item prompts, drafted from the vault's own concept notes |
| `keys.json` | The answer keys. A model under test must not open it |
| `pending.jsonl` | Unscored canary picks written by `submit` |
| `trials.jsonl` | The append-only scored log |

`trial` finds the vault from `--vault`, then `$VAULT_ROOT`, then the nearest parent directory that holds `.understory/`.

## Limits

- The key is kept out of the prompt, not out of reach. A model that opens `keys.json` invalidates its own trial.
- A canary tests error detection on a short numbered text. It does not test explanation quality, pacing or whether the learner learned anything.
- Items written by one model may suit that model. An item every model misses is more likely a bad item than a hard one; check it by hand.
- Counts for one cell come from a handful of items answered repeatedly, so they measure consistency on those items more than breadth.

## Tests

```bash
python3 -m unittest evals/model-trials/test_trial.py
```
