# Playbook: GRE

Pursuit: `30_Academic Operations/GRE/PURSUIT.md` (target window and score goals). Engine decks: `Theory::GRE-Vocab::*`, `Theory::GRE-Verbal::*`, `Theory::GRE-Quant::*`.

| Task | Do | Reference |
|---|---|---|
| New vocabulary | `study_cli.py sort` in a terminal (keypress), then meaning groups in `session.md` | `../references/gre/lewis-etymology/` for roots |
| Text Completion / Sentence Equivalence | ask the operator to find the clue and predict a word before seeing choices; grade with a verdict | `../references/gre/ets-verbal/` |
| Reading Comprehension, arguments | have the operator state the conclusion and the assumption before answering | `../references/gre/powerscore-verbal/` |
| Quant | timed sets; the operator solves on paper first; check against ETS conventions (e.g. figures not drawn to scale, integers vs reals) | `../references/gre/ets-math/` |
| Mock section | `compose --mode exam --pursuit GRE --minutes 21` (12-question section pace) | — |

Never answer a practice item before the operator commits to an answer; log the verdict either way.
