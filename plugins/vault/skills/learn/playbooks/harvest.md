# Playbook: Harvest (love sector)

For turning something met in daily life into something the engine keeps alive (vault ADR-0026). Four stages; only the third is scheduled.

1. **Encounter.** One `#encounter` line in the daily note, usually captured at the evening debrief. Nothing more is required.
2. **Source.** When the encounter is a work (book, film, game, paper, talk, course), a `10_Literature/` note from the literature template with `medium:`, `interest:`, `status:`. Consuming the work is never scheduled.
3. **Harvest → idea.** Ask the operator for 1–3 ideas worth keeping, each phrased as a question, in the source note's Harvest section. For each idea the operator wants to keep, a concept note goes in `20_Concepts/<Field>/`. If they need to own the idea, they write it in their own words first; you check it and fix what is wrong. Otherwise you may draft it.
4. **Hub.** Make sure the field's hub in `50_Personal/Interests/` lists that folder in `covers:`; propose the diff if not. Then `study_cli.py sync`.

Cross-sector questions (e.g. game design's flow channel against difficulty calibration in the study engine) belong in `session.md` nested tasks, built only from ideas that are already stable.
