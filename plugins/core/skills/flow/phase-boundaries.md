# Phase boundaries and portable context

A phase is a useful description of work such as discovery, specification,
implementation, or review. Moving between phases is not itself evidence of
progress, a permission gate, or a reason to run a context-management ceremony.
Continue when the current context and tools serve the next step.

## Reconsider the route when the work changes

At a meaningful transition, check whether the objective, evidence, constraints,
or consequences changed. Keep the current approach when it still fits. Change
it when new evidence invalidates an assumption, the user changes the desired
mode, a required capability is unavailable, or the next step needs a different
kind of work.

Choose a context transition only when it helps the task:

- Continue in place when the next action depends on current discussion or
  working files.
- Use a fresh context when earlier exploration is no longer useful and the
  host supports that action.
- Create a portable handoff when the work moves to another harness, directory,
  or person. Preserve the goal, current state, relevant evidence, decisions,
  remaining work, and constraints.
- Delegate a bounded task when the host supports delegation and independent
  execution will help. Keep ownership of integration and review.
- Summarize or compact when it will make the next step easier to manage; retain
  details that remain primary evidence.

Use controls the current host actually provides. Do not promise a particular
command, isolation boundary, token threshold, lossless transfer, or background
behavior unless the host contract confirms it.

## Portable handoff contents

When a handoff is useful, include only the context needed to continue:

1. Desired outcome and the user's current work mode.
2. Relevant files, tools, sources, and their availability limits.
3. Decisions already settled, with the reason for each and the evidence that
   matters to them.
4. Current state, written as what is true ("logout is not started"), not as
   orders ("implement logout"). The next agent chooses its own actions.
5. Traps and dead ends: approaches already tried that failed, and the obvious
   move that is wrong here.
6. Next useful action, open uncertainty, and constraints.

Point to plans, ADRs, issues and commits by path instead of copying them. Skip
anything the project's AGENTS.md or CLAUDE.md already says. Never include
secret values; say where credentials live.

For repository work, distinguish an observed result from an assumption and
include the exact verification already run. For personal context, link only
the project-relevant material; a handoff does not authorize wider disclosure.
