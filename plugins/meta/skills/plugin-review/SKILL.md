---
name: plugin-review
description: Audit a foreign plugin, skill, or marketplace before adopting it into this repo.
trigger: plugin.*review|review.*plugin|audit.*plugin|vet.*(plugin|skill|marketplace)|before.*adopt|candidate.*(plugin|skill)
source: builtin
---

# /plugin-review -- Foreign Artifact Audit

Audit a plugin, skill, or marketplace **before** it enters this repo.

`SkillAuditor` audits skills field-kit already owns and explicitly skips vendored
trees. `TwoAxisReviewer` audits a diff we wrote. [`meta:cannibalize`](../cannibalize/SKILL.md)
is a prose recipe with no mechanical gate. Nothing audited a *candidate*. This does.

## Usage

```bash
R=plugins/meta/skills/plugin-review/scripts/plugin_review.py

python3 "$R" <path> --repo-root .                    # all four layers
python3 "$R" <path> --layers provenance --repo-root .  # license + deps + drift + overlap
python3 "$R" <path> --repo-root . --json report.json   # machine-readable
```

Exit code is the gate: **1** if any `CRITICAL` or `HIGH` finding survives, **0** otherwise.

## The Four Layers

| Layer | What runs |
|---|---|
| `structure` | Wraps `claude plugin validate --strict`, plus the vendored per-component validators in `scripts/` |
| `cost` | Wraps `claude plugin details` for projected token cost; flags plugins over `--always-on-ceiling` |
| `usage` | Reconstructs the `/skill-doctor` report from Claude `Skill` calls (`skill_tool`), Claude `Read` (`path_read`), and Antigravity transcripts (`antigravity`) |
| `provenance` | License, dependency/network surface, description-vs-source drift, vendored-copy drift, overlap |

No layer makes a model call. The whole review runs offline.

### Why `usage` exists

`/skill-doctor` reports per-skill listing cost, 7-day tokens/uses, and never-invoked
warnings. It is **early-access and gated off in most builds**: check with
`claude -p "/skill-doctor"` before assuming it exists. Its data is local session
transcripts, not model calls, so the `usage` layer rebuilds the report from three
unmerged sources: Claude `Skill` calls (`skill_tool`), Claude `Read` of a `SKILL.md`
(`path_read`), and Antigravity transcripts under `~/.t3` and `~/.gemini`
(`antigravity`, from `view_file`, `client_view_file`, `read_file`, and reading shell
commands). Pass `--no-antigravity` to skip the Antigravity scan.

This is also the affordable substitute for an ablation study. `claude plugin eval
--ablation with-without` measures whether a skill *helps when it fires*, and costs
money per case. Usage telemetry answers whether it fires **at all**, for free, and
a skill carrying always-on cost with zero invocations is a strict loss that needs no
ablation arm to justify retiring.

Scope the window with `--usage-window 7` to match `/skill-doctor`'s default; omit it
for all-time.

## Reading the output

Findings carry `severity`, `title`, `detail`, `location`, `recommendation`, and
`effort` (S/M/L). Only `CRITICAL` and `HIGH` block.

Two distinctions the tool makes that matter when you read it:

- **Code vs. prose.** A dependency signal in executable source is a behavior; the same
  string in a markdown file is a mention. `meta:cannibalize` names `npm install` as a
  liability to *avoid*, which is not the same as calling it. Prose-only hits are
  downgraded and relabelled. The exception is signals that are actionable wherever they
  appear, like `npx` against an unpinned remote ref, which is an install instruction
  rather than a caution.
- **Claim true-but-expensive vs. claim false.** The drift check fires only when a
  description promises a capability *and no implementing code exists*. A plugin whose
  "semantic search" is real embeddings gets a dependency finding, not a drift finding.

### Why `vendored-copy drift` exists

`meta:cannibalize` step 5 requires a provenance header pinning the upstream commit on
every grafted file. Writing that header was the whole of the discipline: nothing ever
re-read it, so a pin went stale silently and a stale validator passes while checking the
wrong schema.

This diffs each grafted body against the marketplace copy the harness has already
installed on this machine, offline like every other layer. A file whose upstream is not
installed here reports as *unverifiable*, never as clean.

A graft may legitimately differ from upstream. Record the size of that difference in the
header and the check stays quiet at exactly that size:

```
Deviation: 2 lines - upstream's file ends with a stray chat artifact. Dropped here.
```

The number is the point. An unexplained diff is `MEDIUM`; a diff matching the recorded
count is silent; a diff that has since grown reports again, naming what the header
sanctions. The exemption cannot outlive the thing it explains.

## Where this fits

Run it at **step 2 of [`meta:cannibalize`](../cannibalize/SKILL.md)** (Anatomize), after
isolating the candidate in `.scratch/vendor/<name>` and before any grafting. A `CRITICAL`
finding means step 5 cannot be completed: with no license there is nothing to record in
a provenance header, so the graft is not legally finishable regardless of merit.

## Limits, read before quoting a verdict

- **A clean report is not evidence the artifact is good.** It means no *mechanical*
  problem was found. Prompt quality, correctness, and whether a skill actually helps are
  all outside what this measures.
- **The description-drift check is a keyword heuristic.** It catches an unbacked claim. Read the source anyway for anything you intend to adopt.
- **Vendored-copy drift compares against what is installed here, not against upstream
  `HEAD`.** A marketplace this machine has not refreshed reports in-sync while upstream
  has moved. It answers "has the copy I pinned diverged from the copy I have", which is
  the question a re-vendor decision actually turns on.
- **`usage` sees only local transcripts, and path reads have limits.** A skill unused
  here may be used elsewhere. A path read counts any read, including one made while
  editing or reviewing the skill. Reads through globs (`cat plugins/core/skills/*/SKILL.md`),
  wrappers (`xargs`, `sudo`), and shell keywords (`if ... then cat`) are not counted.
  Installed `.gemini/skills/<name>` and `.agents/skills/<name>` copies are attributed
  by bare name.
- Do not report `PASS`, `VERIFIED`, or `shipped` on the strength of a clean exit code.
  Quote the exit code and the finding counts, and say what was not checked.

## Vendored assets

`scripts/` and `references/` carry material vendored from
[`anthropics/claude-plugins-official`](https://github.com/anthropics/claude-plugins-official)
`plugins/plugin-dev/` at commit `b819188`, Apache-2.0. Each file has a provenance header;
attribution and the list of modifications are in [`NOTICE`](../../../../NOTICE) at the repo
root. Only the *review* half was taken; the authoring half duplicates
[`meta:writing-skills`](../writing-skills/SKILL.md).

Re-vendor rather than editing in place. The `Finding` schema is grafted from
`tonone-ai/tonone` `team/shared/report_schema.py` (MIT).
