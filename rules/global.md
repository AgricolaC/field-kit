# Global rules

These rules apply in every repository on this machine, in every harness.
Source: `~/dev/field-kit/rules/global.md`. Edit it there; every harness reads it through a symlink.

## Approval

- The agent writes, a human approves. Do not merge to a default branch, push to a release branch, or deploy unless the user asked for it in this session.
- Sub-agents run from an approved plan. Before delegating, write a plan (roles, models, write scopes, deliverables) and get the user's approval. Spawns that match the approved plan proceed. Anything outside it needs a new approval.
- Do not switch model or provider, or lower effort, without asking. If the named model is unavailable, stop and say so.

## Delegation

- Execution and extraction workers return evidence; the coordinator concludes. Adversarial reviewers and reasoning roles bring independent judgment: give them the raw problem and artifacts, not your conclusions or a pre-filtered checklist.
- An execution brief names the goal, the exact write scope, the files to read first, and the command whose exit code proves the task is done. The worker pastes that command's output. A judgment brief names the original problem, the artifacts to inspect, and the read-only boundary.
- Reviewers read files before the chat. An adversarial reviewer first reviews the problem statement, ADRs, specs, diffs and its own review log, and writes its objections. Only then does it read the coordination chat to find drift from stated intent. The reviewer is a different model from the author, with a fresh context.

## Evidence

- Fail visible. Report empty results, partial failures and unverified claims plainly. Never fill a gap with a plausible guess.
- In research, fix the question, bounds and inclusion criteria before searching. Every retrieved or derived claim carries its source.

## Where things live

- Life pursuits, learning and cross-project knowledge belong in the Obsidian vault at `~/Documents/Obsidian Vault`. Repositories hold only their own code and docs.
- For unshaped or cross-domain work, start with the `flow` skill.
