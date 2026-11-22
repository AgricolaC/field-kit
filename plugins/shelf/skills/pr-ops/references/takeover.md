<!--
# ---------------------------------------------------------------
# VENDORED: Adapted from `t3dotgg/tstack`; re-derive rather than patching blindly.
#   Source:    https://github.com/t3dotgg/tstack
#   Path:      skills/takeover/SKILL.md
#   Commit:    11e37a74d0a6868c121cd0910ab2b3bd9873b92a  (2026-11-11)
#   Author:    Theo Browne
#   License:   MIT
#   Adapted:   plugins/shelf/skills/pr-ops/references/takeover.md: wired cross-references to field-kit paths
#   Deviation: 53 lines: restructured with headings and bullets, wired cross-references to sibling pr-ops references and field-kit PR standards
# ---------------------------------------------------------------
-->

# Takeover

Take responsibility for finishing the original goal while preserving the original contributors' credit. Do not defend an implementation just because another agent already built it.

## Audit the handoff

1. Read the source PR, branch, or thread, including review findings and the user's later corrections.
2. Resolve the handoff to the actual code and current head, and account for uncommitted work.
3. Treat the handoff as context, not proof.

## Branching and authorship

- For a replacement PR, import the original commits onto a new branch and add your fixes separately.
- Honor an explicitly requested in-place or stacked continuation instead.
- Do not overwrite unrelated work or change the original PR without authorization.
- Preserve Git authorship and existing co-author trailers. Credit the original contributors in the PR description and link the original PR when there is one.
- If the work will be squashed, preserve human author and co-author credit in the merge commit too, using verified identities rather than guessed emails. Model attribution is not a substitute for contributor credit.

## Update and verify

- Use [`modernize.md`](modernize.md) to update the continuation against its intended base and current architecture.
- Rework what is necessary to finish the same goal, not unrelated features. Simplify the implementation without dropping intended behavior or surfaces.
- Recheck the source PR too: it may have improved while you were working.
- Independently verify the original failure and realistic workflows, following repository guidance and permissions. Green mocked tests do not prove the user experience works. State what remains unverified.

## Filing, monitoring, and handoff

- When the requested finish includes a PR, follow `plugins/craft/references/opening-a-pr.md` to file or update it, then monitor it with [`babysit-and-comments.md`](babysit-and-comments.md) rather than stopping at creation.
- Use the comment attribution format in [`babysit-and-comments.md`](babysit-and-comments.md) for replies.
- Merge or close the original PR only when explicitly authorized.

## Report

Report what you inherited, what you changed, how you verified it, how credit was preserved, and any remaining decision.
