# 0030 — Model Choice Without a Registry

**Status:** Accepted — 2026-11-03

## Context

ADR-0029 established a static 3-tier model and effort registry (`model_governance.py`, `resolve-power-tier`). In practice, this registry drifted immediately from operational reality: it named `gemini-4-argon` for Tier 1, but the live host catalog in that session offered only `gemini-3.8-flash`. The promised "weekly benchmark refresh" never existed, and the human owner regularly overrode the hardcoded tiers to match actual needs and available quotas. Managing static tier mapping introduced cognitive drag, unmaintainable code, and runtime failure points without improving routing accuracy.

## Decision

Retire the static model registry and tier resolution scripts. Replace them with lean runtime model choice invariants:
1. **Named or Inherited**: Use the model the user names for a role; otherwise inherit the current model.
2. **Catalog Authority**: The host's live catalog is authoritative for availability.
3. **Fail-Closed Escalation**: If a requested model or provider is unavailable, rate-limited, or rejects an option, stop and ask; never silently switch providers or lower effort.
4. **Cross-Family Reviewers**: Prefer a reviewer from a different model family than the author when the user has not named one.

## Consequences

- **Removed Complexity**: Deleted static registry engine `plugins/core/scripts/lib/model_governance.py`, its unit test `plugins/core/scripts/lib/test_model_governance.py`, and the CLI resolver `plugins/core/skills/flow/scripts/resolve-power-tier`.
- **Aligns with Host Reality**: Model selection reflects what the host platform actually exposes rather than what a frozen file claims.
- **Fail-Safe Operation**: Prevents unapproved cross-provider fallback or silent reasoning downgrade when models are constrained.
