# 0034: Measured outcomes and a protected remote

**Status:** Proposed, 2026-11-16. Amends decision 7 of [ADR-0032](0032-global-rules-and-delegation-protocol.md).

## Context

ADR-0032 decision 7 kept no outcome ledger. Skills improve through human batch reviews, because experiments cost more than they return for a personal repository.

Two facts change that weighing. The delegation protocol already produces what an eval case needs for every delegated task: a brief, a base commit, a Done command, a diff and a reviewer verdict. The vault's `.sdd/2026-09-21-primer/` holds five such sets, so cases do not have to be written by hand. And the only measured comparison so far, the 2026-10-13 pilot, ran once per arm. Both arms scored 10/10, and the field-kit arm used 106,568 input tokens against 39,982.

field-kit's private GitHub repository has existed since 2026-07-13, but the local clone had no remote configured until 2026-11-16. The five most recent runs of `.github/workflows/verify.yml` all failed, including the run on `main` that day, and nothing brought those failures to the owner. "Do not merge to a default branch" is a rule agents are asked to follow; no server enforces it.

## Decisions

1. **Outcomes are measured.** A passive ledger records one row per plan role when a plan closes: model, effort, reviewer verdict, remediation rounds, and whether the Done command passed the first time. A replay suite reruns past delegated tasks from their base commit and scores them with their Done command.
2. **Kill rule.** If the first batch of replays cannot separate the scaffold-on arm from the scaffold-off arm beyond the spread between repeated runs of one arm, replay work stops and skills go back to improving through batch reviews alone. Whether the passive ledger stays is decided then. The batch size and the repetitions per arm are free parameters, set after the first runs show the spread.
3. **Batch reviews continue.** The four-question rubric stays. Measurements feed it; they do not replace it.
4. **field-kit stays in its private GitHub repository,** the host the vault already uses, and the local clone keeps it as `origin`. `main` is to be protected: an agent's credentials can push branches and open pull requests, and cannot merge.

## Considered options

- **Passive ledger only.** No replays and no ablations. It cannot tell whether a skill changes a result, which is the first question of the batch rubric.
- **A self-hosted remote.** No third party holds the repository, but the owner runs and maintains CI.
- **No remote.** Durability rests on backups alone, CI stays unused, and human approval of merges stays a prompt rule.

## Consequences

- **Decision 4's protection is not in force.** On 2026-11-16 GitHub answered HTTP 403 for both branch protection and rulesets on this repository: a private repository needs GitHub Pro for either. The alternatives are a paid plan, a public repository, or a self-hosted remote.
- Protection alone does not stop an agent merging. Agents act with the owner's own token, which can merge any pull request the owner can. "Cannot merge" needs a separate agent credential and a rule that requires the owner's approval. That credential belongs with the isolated runner.
- The repository's content is on GitHub, including 105 tracked files that name local paths. A regular-expression scan of the full history on 2026-11-16 found secret-shaped strings only in the redaction fixtures of `plugins/core/scripts/lib/test_routing_miner.py`. No dedicated secret scanner was run.
- `bin/check-intake` must compare against `main`. `origin/master` is a stale branch from the earlier history.
- Replay runs spend tokens. The trace store comes first, so their cost is known before the suite grows.
