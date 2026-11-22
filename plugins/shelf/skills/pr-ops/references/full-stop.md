<!--
# ---------------------------------------------------------------
# VENDORED: Adapted from `t3dotgg/tstack`; re-derive rather than patching blindly.
#   Source:    https://github.com/t3dotgg/tstack
#   Path:      skills/full-stop/SKILL.md, skills/full-send/SKILL.md
#   Commit:    11e37a74d0a6868c121cd0910ab2b3bd9873b92a  (2026-11-11)
#   Author:    Theo Browne
#   License:   MIT
#   Adapted:   plugins/shelf/skills/pr-ops/references/full-stop.md: self-contained full-stop handoff with Proof, Testing permission, Readiness gate, and Asking rules
#   Deviation: 95 lines: merged full-stop with full-send proof/gate sections, stripped auto-merge, and kept project, global, and user ask-first rules above skill guidance
# ---------------------------------------------------------------
-->

# Full Stop

Complete the work end-to-end and stop with the PR ready for the user to merge. Never merge it.

## No merging

- You may commit, push, rebase, fix conflicts, and use `--force-with-lease` on this task's branch.
- Never merge, enable auto-merge, enter a merge queue, push to the default branch, bypass branch protection, or delegate those actions.
- Disable existing auto-merge and remove the PR from any merge queue before work begins; check again before each push. Report these changes. If you cannot prevent automatic merging, report the blocker before proceeding.

## Workflow

1. **Finish the change.** Complete the user's goal with the smallest change that works. Fix the case that happened, not every case that could. If you are on the default branch, create a branch first.
2. **Prove it.** Gather direct proof for every change you made (see Proof below).
3. **Review the diff.** Run the repository's review discipline (`craft:code-review` or an approved review plan) over the final diff.
4. **File or update the PR.** Rebase onto the latest default branch first. Add one short line to the PR description stating how you proved the change.
5. **Babysit the PR.** Follow [`babysit-and-comments.md`](babysit-and-comments.md). Fix real findings and CI failures, and get proof for each fix before pushing.
6. **Stop at the readiness gate.** Recheck the live PR and hand off unmerged (see Stop at the gate below).

Stay active through step 6. If you end your turn while checks or configured gating bots are pending, the work stops. Wait with the watcher from [`babysit-and-comments.md`](babysit-and-comments.md). In T3 Code, call `unwatch_pull_request` before handoff or a question.

## Testing permission

An explicit "full stop" request authorizes direct runtime and UI verification needed for Proof within the repository's rules. Project `AGENTS.md`, global rules, and explicit user ask-first instructions still outrank this skill.

- Where allowed, this covers computer use, browser automation, simulators and devices, running the app or a dev server, screenshots, and visual checks. Use the method that gives direct proof and list it in the report.
- Rules about how to test still apply: follow rules that name the correct command, fixture, or check.
- This covers only tests needed for this task. It does not grant permission for production changes, data deletion, or any action under Asking the user. It never bypasses a harness or system approval prompt.

## Proof

Proof is evidence you observed yourself in this session: command output, a reproduction, or a screenshot. Use the most direct proof the change allows:

- Reproduce the original failure, apply the fix, then watch the same reproduction pass.
- Run the checks that the repo's CI runs (typecheck, lint, tests).
- Add one focused test that fails without the fix when the behavior has none and the repo has a test setup.
- For UI and runtime behavior, run the app and look at the change. Green mocked tests do not prove the user experience works. Attach screenshots to the PR when they help and you have a way to upload them.

When you cannot find a way to prove a change, you do not have full confidence. Ask the user.

## Readiness gate

Ready to merge means all of these are true on the latest commit:

- Your proof covers every change in the diff.
- Required checks are green.
- Any configured gating review bots have finished, and each finding is fixed or dismissed with a written reason.
- No human review still requests changes.
- The branch is up to date with the default branch, and GitHub reports it as mergeable.

Proof and review must cover the final diff; recheck behavior changes and meaningful conflict fixes before handoff.

## Asking the user

When you need user input during an unattended run, use the harness's question tool so the thread shows that it is waiting. Put all context in the question: the PR link, what blocks you, and the options with your recommendation first.

Ask only when you cannot continue alone:

- You cannot prove the change.
- The readiness gate cannot pass, and you cannot fix that yourself.
- The next step is outside the task's grant: deleting data, touching production, changing things outside the repo, closing a PR, or force-pushing any other branch.
- The goal is ambiguous in a way that changes the result.
- Another PR makes this one obsolete.

Decide everything else with sensible defaults and list those decisions in the report. If no question tool is available or no answer returns, leave the PR open and unmerged and start your final message with the question.

## Stop at the gate

Fetch the target branch and check the live PR's head, base, checks, reviews, and mergeability. Confirm it is open, not a draft, and not set to merge without the user. If someone else merged it, report that instead.

- **Ready to merge:** the readiness gate passes. Leave the PR open and unmerged.
- **Waiting for required approval:** only human approval remains. Confirm that this is the actual blocker.
- **Blocked:** explain what prevents readiness, what you tried, and what is needed.

In T3 Code, call `unwatch_pull_request` before the handoff or a question. Report the PR link, final head, verdict, proof, reviewer outcome, and remaining risks. State whether the PR is still open and unmerged.
