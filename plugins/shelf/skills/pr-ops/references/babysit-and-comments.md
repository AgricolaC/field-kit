<!--
# ---------------------------------------------------------------
# VENDORED: Adapted from `t3dotgg/tstack`; re-derive rather than patching blindly.
#   Source:    https://github.com/t3dotgg/tstack
#   Path:      skills/babysit-pr/SKILL.md, skills/leaving-pr-comments/SKILL.md
#   Commit:    11e37a74d0a6868c121cd0910ab2b3bd9873b92a  (2026-11-11)
#   Author:    Theo Browne
#   License:   MIT
#   Adapted:   plugins/shelf/skills/pr-ops/references/babysit-and-comments.md: merged watcher and comment rules
#   Deviation: 119 lines: merged babysit-pr and leaving-pr-comments, reflowed prose, de-hardcoded gating bots to --gating-bots, and invoked pr-wait via ${CLAUDE_PLUGIN_ROOT}
# ---------------------------------------------------------------
-->

# Babysit PR and leaving PR comments

Monitor a pull request through CI and review, and attribute every agent-authored comment clearly.

## Waiting

Never write your own watcher, polling loop, or `sleep` loop. Use one watcher per PR: `watch_pull_request` in T3 Code, `pr-wait` everywhere else. Never run both on the same PR. Every watcher on a GitHub account shares one rate limit.

### In T3 Code: `watch_pull_request`

Handle existing checks and comments first. Then call `watch_pull_request` and end your turn. T3 Code wakes you with a message when a check fails, required checks pass, someone comments or reviews, or the branch conflicts.

- **Only the thread that owns the PR watches it.** If you are a delegated child task, never call `watch_pull_request`. The parent owns the PR. Do not watch PRs you are not working on.
- **A wake is news, not a merge decision.** Check the readiness gate yourself.
- **Unwatch when you hand off.** A watched thread stays in Working and out of the user's inbox. When you stop (ready, blocked, or asking the user a question), call `unwatch_pull_request` first. A merge or close ends the watch on its own.
- **Rate limit recovery:** "Stopped watching, could not read it" usually means GitHub's rate limit is used up. Run `gh api rate_limit --jq .resources.graphql` before watching again. If `remaining` is near 0, wait for `reset` with one background command, then watch again. Never watch again in a tight loop.

### Everywhere else: `pr-wait`

Wait with the bundled script:

```bash
${CLAUDE_PLUGIN_ROOT}/skills/pr-ops/scripts/pr-wait <pr> [--repo owner/name] [--until ready|green|any-change] [--interval 20] [--gating-bots bot1,bot2]
```

It prints one line per real event. It exits `0` when the `--until` condition is met or the PR merges, `1` when it needs action (a required check failed, conflicts, unresolved threads, `BEHIND`, PR closed), and `2` on bad input or lock collision.

- `ready` (default): required checks green, zero unresolved threads, and any bots passed via `--gating-bots` finished on the current head.
- `green`: required checks only.
- `any-change`: exit on the first event.

In Claude Code, run it with the Monitor tool (`timeout_ms: 3600000`), so each line wakes you. Without a monitor, run it as one long command. It ends on its own.

Start it again after you push, after you handle an exit `1`, and after a resume. It remembers what it already reported, so nothing that arrived in between is lost. If it reports another pid already watches the PR, do not start a second one. Kill the old one only if its events do not reach you.

With either watcher: when an event needs no action, end your turn without a message. Never post or say "still waiting".

## GitHub rate limits

`gh pr create`, `gh pr view`, and `gh pr checks` use GraphQL. When GraphQL is used up, the REST limit is separate and usually still has room. Use `gh api repos/<owner>/<repo>/pulls/<n>` to read a PR, and `gh api repos/<owner>/<repo>/commits/<sha>/check-runs` for checks.

## Reviews

- Act only on checks and comments newer than the latest push.
- Verify every bot finding against the source before changing code. Fix real findings and CI failures, distinguish repository failures from infrastructure flakes, and reply with a written reason when dismissing false positives.
- If the repo has `.macroscope/check-run-agents/*.md`, read those rules before replying to a Macroscope finding.
- CodeRabbit is advisory by default. Treat its findings like any other finding, but do not wait for it or hold a PR for it unless explicitly listed in `--gating-bots`.
- Keep the PR at the size the user's goal needs. Fix real bugs in the intended case. Decline unneeded tests, speculative edge-case guards, extra compatibility layers, and minor performance tweaks with a written reason and list them as follow-ups. Prefer the fix that deletes or narrows code.
- Attach screenshots and videos when they help and you have a way to upload them.

## Base branch and readiness

Keep an eye on changes to the base branch and rebase when needed. `pr-wait` reports when new base commits touch this PR's files, and when the PR becomes `BEHIND` or `DIRTY`. `watch_pull_request` reports conflicts only, so check for `BEHIND` yourself before calling the PR ready.

If an overlapping PR makes this one obsolete, stop monitoring, report it to the user, and ask before closing the PR unless closure was explicitly authorized.

If nothing has changed, stay quiet rather than posting filler comments. Stop when `pr-wait` exits `0`, or in T3 Code when the readiness gate passes on the latest head. Merge only when the user explicitly requested it in this session; otherwise report that the PR is ready. Before any user-approved merge, run `git fetch` and recheck the PR: never merge when `BEHIND` or `DIRTY`, or when base commits landed after the last green run touch this PR's files.

## Leaving PR comments

Prefix every agent-authored comment left on the user's behalf with this GitHub note callout:

```md
> [!NOTE]
> 🤖 **<model> responding on behalf of <user>**

Actual comment starts here.
```

- Use the verified public name of the model that wrote the comment, and the user's name or GitHub login. If the harness does not expose a model name, use the harness name. Do not guess.
- Before posting, check the entire comment, including quoted text and attachments, for secrets and private details.
- Keep the attribution inside the note and the actual reply outside it. The context line must start with the robot emoji. Do not add a horizontal rule, Setext underline, heading, signature footer, or a second attribution.
- Apply this format to top-level PR comments, inline review comments, replies to bots or reviewers, and written explanations used before resolving or dismissing feedback. Do not add it to PR descriptions, commit messages, or text the user explicitly asked to post verbatim without attribution.
- Write the comment in a direct style: lead with the conclusion, cite the relevant code or check, avoid filler or canned thanks, and separate verified facts from judgment.
- Preview the final Markdown before posting so quoting and blank lines render as shown. After posting, verify that GitHub returned the comment or review URL. Resolve a review thread only after its response posted successfully.
