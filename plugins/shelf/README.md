# shelf

Where cannibalized material lands.

This plugin is **switched off**. Its skills are installed, version-controlled and
one toggle from live, and they cost zero router attention while they sit here.
That is the whole point: acquiring is free, routing is not.

## Putting something here

Follow `meta:cannibalize`. A shelved skill is finished work, not a draft — it
carries its provenance header naming author, repository, commit and licence, and
it would work if enabled today. What it lacks is a session that reached for it.

Record why it is here in one line at the top of the `SKILL.md` body: what it does
and what would have to happen for it to leave.

`bin/check-intake` holds the bar: a shelved skill names its origin (a `source:`
frontmatter line or a `PROVENANCE.md`), keeps `SKILL.md` within 150 lines, and
keeps its folder under 512 KiB. Harvest the mechanism, not the repo. Every new
skill or plugin lands here first.

## Taking something off

    git mv plugins/shelf/skills/<name> plugins/<destination>/skills/<name>

Do this the first time you reach for it and find it missing, and name that
session in the commit message. Never in advance. Append the promotion to
`PROMOTED.md` (`- YYYY-MM-DD plugins/<destination>/skills/<name> — <who approved, why>`);
`bin/check-intake` fails without it.

## What the shelf is not

**Not a demotion target.** A skill that routed you wrong is deleted, in that
session, by whoever hit it. Moving it here instead turns an inbox into an archive
nobody prunes.

**Not a lifecycle.** There are two states, on the shelf and off it, and one
verb for each direction. No stages, no status field, no promotion criteria
beyond the sentence above.

**Not a place to skip provenance.** Licence obligations attach on copy, not on
enable. Apache-2.0 NOTICE requirements and CC BY-SA ShareAlike bind material
sitting here exactly as they bind material in an enabled plugin.
