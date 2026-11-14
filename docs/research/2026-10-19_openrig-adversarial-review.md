---
question: Should field-kit adopt OpenRig as a complement or replacement?
date: 2026-10-19
verdict: Complementary runtime; defer general adoption and avoid importing its overlapping process layer.
evidence-floor: U
---

# Investigation: OpenRig adversarial review

## Decision and retrieval contract

Decide whether to adopt OpenRig wholesale, use it alongside field-kit, selectively borrow mechanisms, or defer. Inspect the public repository at a pinned commit and compare it with this local field-kit working tree. Do not install OpenRig, launch agents, modify harness configuration, or send messages externally. Static inspection and isolated tests may write only to temporary review directories.

## Verdict

OpenRig complements field-kit at a different layer: persistent processes, durable work ownership, inter-session delivery, recovery, and operator visibility. It could replace some orchestration glue, but not field-kit's cross-domain skills, personal curation, vault seam, or command guards.

The runtime contains substantial, thoughtful systems engineering. Two reproduced failure paths and permissive operator defaults prevent recommending it as a default installation over this machine's existing provider homes. High ROI remains unproven; the conservative decision is to defer adoption unless persistent agent operations are already a measured bottleneck.

## Load-bearing claims

| Claim | Grade | Settling evidence |
|---|---|---|
| OpenRig supplies a distinct runtime layer. | A | SQLite queue/outbox, runtime adapter, snapshot and restore implementations; local field-kit skills and orchestration scripts. |
| Implementation quality is substantive, with specific operational defects. | A | Transactional handoff source and negative tests; independent fault injection into original config/rollback methods. |
| Default integration preserves the existing operational boundary. | A: contradicted for permissions; U for hook coexistence | Kernel launch policy, config writers, inline Codex hooks versus field-kit's hooks.json. |
| Benefits outweigh adoption and maintenance costs here. | U | No comparative productivity/cost trial was run; reviewed docs and eval scaffolding do not settle this. |

Grades: A = direct pinned source or executed probe; B = accountable maintainer report; D = inference; U = unresolved. Recommendations below are D over the evidence, not measured productivity claims.

## Evidence

All upstream paths refer to commit `4a867bdf43acaf2d0eada8299bd41f5973eeb664`, read 2026-10-19. Links pin that revision. The checkout's package version is 0.6.11, but it is main after the published 0.6.11 release, whose release notes identify `379f0a0d` as the build. Findings here must not be automatically attributed to the published npm package.

### 1. Distinct value and overlap

| Capability | field-kit today | OpenRig contribution |
|---|---|---|
| Domain expertise and methods | Curated engineering, design, research, science and personal skills | Mostly rig operation, team roles and some familiar process skills |
| Enforcement | Machine-wide deny-dangerous hook and repository checks | Native launch permissions, trust/bootstrap integration, its own operational guards |
| Agent coordination | Swarm worktree/review scripts plus host-native agents and chats | Daemon-owned seats, identities, topology, persistent queue and messages across CLI runtimes |
| Continuity | Handoff documents and Git artifacts | SQLite state, snapshots, provider resume tokens and restore classification |
| Personal context | Vault and project seam | No equivalent demonstrated in the inspected system |

Local evidence: [README](../../README.md), [swarm-orchestrator](../../plugins/core/skills/swarm-orchestrator/SKILL.md), [handoff](../../plugins/core/skills/handoff/SKILL.md), [guard wiring](../../plugins/core/hooks/README.md), and [Codex installer](../../plugins/core/scripts/lib/codex_install.py). The current host already exposes native agent and chat-management tools; their availability is session-specific and does not establish OpenRig-equivalent durability.

Upstream [architecture](https://github.com/mvschwarz/openrig/blob/4a867bdf43acaf2d0eada8299bd41f5973eeb664/ARCHITECTURE.md) maps daemon, CLI, TUI, maintained web UI, SQLite, tmux and provider adapters. Its own map is pinned to an earlier commit, so behavioral claims were checked in current source.

The process skills are partly shared ancestry: TDD, systematic debugging and completion verification explicitly identify Obra Superpowers in their frontmatter. Importing these wholesale adds little to field-kit's existing methods. OpenRig's review-team skill also introduces a project/mission/slice addressing workflow. That is another operating convention to reconcile, not free capability.

### 2. Strong engineering mechanisms

- **Atomic handoff and wake intent (A).** [Queue repository, lines 1850–1955](https://github.com/mvschwarz/openrig/blob/4a867bdf43acaf2d0eada8299bd41f5973eeb664/packages/daemon/src/domain/queue-repository.ts#L1850-L1955) commits closure, successor and intended wake together, with delivery after commit. The last transaction guard is `this.assertTerminalClosureHasIntent(source.qitemId, newId, input.nudge);`. Lines 978–989 reject an outbox on a different database connection. The corresponding transactional-closure tests inject staging failure and verify rollback of the whole operation. These tests were inspected, not run locally.
- **Concurrency and crash ambiguity (A).** [Outbox handler, lines 297–388](https://github.com/mvschwarz/openrig/blob/4a867bdf43acaf2d0eada8299bd41f5973eeb664/packages/daemon/src/domain/outbox-handler.ts#L297-L388) claims pending deliveries with conditional SQL before external effects. Abandoned sending rows become indeterminate rather than being blindly resent. This is sensible ambiguity handling, not exactly-once delivery or guaranteed eventual pickup.
- **Recovery preparation (A).** [Restore orchestrator, lines 295–340](https://github.com/mvschwarz/openrig/blob/4a867bdf43acaf2d0eada8299bd41f5973eeb664/packages/daemon/src/domain/restore-orchestrator.ts#L295-L340) classifies existing sessions and checks prerequisites before mutation. Snapshot capture shares the database connection and commits its record/event transactionally. Snapshots contain metadata and checkpoints; live provider context still depends on native resume behavior.
- **Tests beyond happy paths (A).** [CI workflow](https://github.com/mvschwarz/openrig/blob/4a867bdf43acaf2d0eada8299bd41f5973eeb664/.github/workflows/tests.yml#L23-L142) defines builds, typechecking, package-content checks, isolated macOS suites, and installed-package restart scenarios with a seeded lost-baton negative control. These are configured checks; this review did not establish the latest remote run result.
- **Some config writers fail conservatively (A).** Current Claude adapter lines 728–754 preserve unreadable/malformed settings; lines 991–1046 preserve user-authored hooks while reconciling owned entries. Do not generalize the Codex defect below to all bootstrap writers.

### 3. Default operator authority conflicts with this workspace's posture

**A, high adoption concern; deliberate behavior, not a hidden vulnerability.** [Native permission store, lines 28–55](https://github.com/mvschwarz/openrig/blob/4a867bdf43acaf2d0eada8299bd41f5973eeb664/packages/daemon/src/domain/native-permission-store.ts#L28-L55) selects full_bypass for Codex seats in the persisted rig named kernel when no policy/profile/selection supersedes it. [Launch argument generation, lines 62–70](https://github.com/mvschwarz/openrig/blob/4a867bdf43acaf2d0eada8299bd41f5973eeb664/packages/daemon/src/adapters/yolo-mode.ts#L62-L70) turns that into:

```text
-s danger-full-access -a never
```

This is separate from the global YOLO switch, which defaults off. Kernel auto-boot is the normal daemon behavior; no-kernel is an opt-out. Authored policy, explicit per-seat choice, or a named Codex profile can override the default.

Claude's kernel allowances include general-purpose interpreters, network commands and home-directory reads; its own source describes these as allowances rather than containment. Neither this nor Codex full access proves field-kit's external command hook stops running. It does mean native sandbox/approval protections cannot be assumed to match the current workspace posture.

### 4. Existing Codex config can be lost after a read error

**A, reproduced conditional correctness defect.** [Codex adapter, lines 902–918](https://github.com/mvschwarz/openrig/blob/4a867bdf43acaf2d0eada8299bd41f5973eeb664/packages/daemon/src/adapters/codex-runtime-adapter.ts#L902-L918) catches a config read error, uses an empty string, and then writes workspace trust to the same path. This is reached by managed bootstrap.

```typescript
    } catch {
      content = "";
    }
```

An injected read failure with a successful write discarded the original model and approval settings and wrote trust-only config. The readable-file control preserved them. This requires the read to fail while the later write succeeds; the review does not claim ordinary readable configs are routinely erased.

Recommended upstream correction: distinguish missing config from failed reads and refuse mutation on the latter; use an atomic preservation-aware writer. No upstream changes or issue messages were sent.

### 5. Restore cleanup can claim zero sessions despite a failed kill

**A, reproduced conditional correctness defect.** [Rollback method, lines 1093–1108](https://github.com/mvschwarz/openrig/blob/4a867bdf43acaf2d0eada8299bd41f5973eeb664/packages/daemon/src/domain/restore-orchestrator.ts#L1093-L1108) ignores the structured result of killSession, suppresses thrown failures, and continues to supersede the session and restore prior database state. The tmux adapter lines 867–905 returns structured failure for refused/failed cleanup.

```typescript
      await this.tmuxAdapter.killSession(sessionName);
```

Injecting a failed kill result still triggered both status supersession and projection rollback. A caller at lines 1267–1271 then reports awaiting-decision and asserts that no session is running. This can make the displayed recovery state disagree with the process state. The probe used injected transport, not a real surviving agent process.

Recommended upstream correction: require confirmed process removal or report cleanup failure/unknown state while retaining the live session projection.

### 6. Compatibility and maintenance cost

**A observations, D cost inference.** Separate OPENRIG_HOME does not isolate provider configuration. The Codex adapter writes CODEX_HOME/config.toml; the default is the normal Codex home. Its inline managed hooks occupy the same config layer where field-kit currently uses hooks.json. Existing inline user hooks are preserved in inspected tests, but sibling hooks.json compatibility with field-kit's guard was not demonstrated. This is an unresolved integration question, not an established guard bypass.

Tracked-source measurements at the pinned commit:

| Surface | Files | Lines |
|---|---:|---:|
| Daemon src TypeScript | 722 | 173,799 |
| CLI src TypeScript | 182 | 50,235 |
| TUI src TypeScript | 72 | 13,922 |
| Web UI src TS/TSX | 304 | 50,459 |

There are 1,705 tracked filenames matching .test. or .spec., and 515 package-lock entries, including development/workspace/platform packages. These are size measures, not test counts or a claim of 515 production dependencies. Central files remain large: queue-repository.ts 4,348 lines, session-transport.ts 3,647, startup.ts 2,593, restore-orchestrator.ts 2,029. Size alone is not a defect; together with provider-specific prompt/terminal handling it establishes a substantial maintenance surface.

Ordinary provider tests use stubs. Live Codex tests are opt-in and require provider credentials/credits; some real-Claude coverage remains placeholder or synthetic. Strong unit and installed-stub tests cannot establish current authenticated provider compatibility. Main's reviewed commit itself fixes recognition of a current Codex trust prompt, illustrating the ongoing compatibility work.

## Verification performed

No dependency installation, daemon setup, native provider launch or user configuration edit was performed. The upstream clone remained clean after review. Node 24.19.0 came from the bundled runtime; the shell's default Node 25 was deliberately not used for tests.

From the upstream temporary checkout, the following five suites ran with Node 24:

```sh
node --test --test-concurrency=1 scripts/gate-lane-ledger.test.mjs scripts/gate-lane-candidate-binding.test.mjs scripts/install.test.mjs scripts/mirror-skills.test.mjs scripts/check-engines.test.mjs
node --test scripts/pr-scenarios.test.mjs
```

Observed: first group 70 passed, 0 failed, 0 skipped; scenario-admission suite 8 passed, 0 failed, 0 skipped. The initial sandbox run blocked loopback fixture servers with EPERM; rerunning the first group with the approved socket permission produced the 70/70 result. These exercise repository tooling and admission logic, not a complete OpenRig deployment or the full daemon suite.

Fault-injection probes extracted the original TypeScript methods and original trust-upsert helper, stripped types using Node's built-in parser, and supplied in-memory filesystem/transport fixtures. Raw observations:

```text
CONTROL: readable Codex settings preserved
REPRODUCED: existing Codex settings discarded after injected read failure
REPRODUCED: failed kill result ignored while session is superseded and projection rolled back
```

The probe script and logs are temporary review artifacts under /private/tmp/openrig-adversarial-probes-20261019.*. They prove the isolated branches; they are not full-adapter integration tests.

The field-kit provenance scanner ran on the upstream root with exit 1: 0 critical, 1 high, 6 medium, 3 low. Its high flags npm-install behavior, expected for an application installer; another flag mistakes a provider-name mention for a Hugging Face model runtime. These heuristics are not validated product defects or an adoption veto. Exact/near skill-name overlap was useful corroboration. Structure/cost/usage layers were omitted because the whole application is not one Claude marketplace plugin and has no usage history here.

## Recommendation and ROI test

**D:** Keep field-kit. Defer OpenRig as a default dependency. Do not import its duplicate process/PM instructions or rebuild its full daemon inside field-kit. Its distinctive mechanisms become valuable when agents need durable ownership and recovery across sessions, runtimes, restarts or hosts. For work completed inside a few interactive chats, native coordination and existing field-kit artifacts already cover much of the immediate need.

A future pilot should use a disposable repository and isolated provider homes, verify the actual field-kit command guard there, disable automatic kernel startup or select explicit constrained permissions, and compare one builder plus one reviewer against the current workflow. Use three comparable tasks and one intentional daemon restart. Measure accepted result quality, human interventions, coordination/recovery minutes, provider usage, and any lost/duplicate work. Adopt only if the persistent runtime removes enough recurring operator work to pay for its integration and upkeep. No such pilot is authorized or run by this review.

Useful design lessons, conditional on a matching problem: atomic handoff plus durable wake intent; separate persisted/delivered/processed states; refuse to call recovery successful without process evidence. Candidate-bound verification receipts may also help, but field-kit's review-package already pins a base/head range, so that idea is an extension rather than a missing capability.

This is not evidence that field-kit's own ceremony is free. [ADR-0026](../adr/0026-adaptive-capability-routing.md) records an easy synthetic pilot with equal 10/10 scores and 106,568 versus 39,982 input tokens for field-kit versus native work. The small experiment does not generalize, but it argues against adding another broad process layer without measuring the marginal benefit.

## Unresolved

- Actual productivity and provider-cost ROI for this user: requires the comparative pilot.
- Native Codex coexistence of inline hooks and field-kit's sibling hooks.json: requires an isolated test against the exact deployed harness version.
- End-to-end cleanup and settings recovery with real providers/filesystem faults: isolated methods reproduced the defects, but no deployment-level failure test ran.
- Full build, daemon/CLI/TUI/UI suites, current remote CI status and exhaustive security properties: outside this review's executed verification.
- Exact applicability of main findings to published npm 0.6.11: release source differs and was not separately audited.

## Follow-up: Plus-only budget

The user clarified that the available budget is ChatGPT Plus at $20/month, with no local models or pay-as-you-go API usage. This makes the recommendation firmer: skip the persistent team deployment for now (D). Multiple active model sessions would compete with direct work for the same allowance; no quota savings or comparative productivity gain has been measured.

Direct source at the reviewed commit: packages/daemon/specs/rigs/launch/kernel/rig-codex-only.yaml declares three Codex agents (advisor, operator and queue worker), plus one terminal-only seat. These are launched before adding a project team. The starter declares two project agents and the factory seven; stock variants mix Claude and Codex, so a Plus-only configuration would need adaptation. Agent count is not a token multiplier: idle processes are distinct from model turns, and the repo does not establish continuous inference by merely keeping a seat open.

[Official OpenAI pricing documentation](https://learn.chatgpt.com/docs/pricing#what-are-the-usage-limits-for-my-plan), read 2026-10-19, states that allowance consumption depends on model, task complexity, context, reasoning, tool use and caching; local messages and cloud chats share the plan allowance, with weekly limits also possible. Local reviews outside GitHub use general usage limits. Extra ChatGPT-authenticated CLI sessions do not create extra subscription allowances. The likely cost is faster quota exhaustion rather than an automatic API bill, provided no paid credits/API billing are enabled.

For this constraint, prefer one primary agent and an occasional focused reviewer. A future OpenRig test should first disable automatic kernel boot and background agent wakes and use one explicitly selected Codex seat. Adding a persistent operator/advisor layer has no demonstrated budget justification here. These are recommendations only; no configuration was changed.

## Provenance

- Read date: 2026-10-19, Europe/Rome.
- Primary source: [OpenRig](https://github.com/mvschwarz/openrig), main commit `4a867bdf43acaf2d0eada8299bd41f5973eeb664`, committer timestamp 2026-10-18T18:49:32-07:00.
- [Published release](https://github.com/mvschwarz/openrig/releases/tag/v0.6.11): maintainer account identifies `379f0a0d` as the release build; treated as B evidence about the release, not a substitute for audited main source.
- Retrieval: shallow Git clone into /private/tmp/field-kit-openrig-review-20261019. Critical source slices independently re-opened through GitHub's file connector at the same commit; browser raw/blob fetches were intermittently unavailable.
- Local baseline: field-kit HEAD `95cd117ade9f1b9d8ebaab8f3c85e7a1b7d85172` plus pre-existing uncommitted changes; compared with the working tree, not a fictional clean baseline.
- Derivations: tracked paths via git ls-files, file line counts, package-lock JSON counts, inspected source, 78 upstream tests and isolated injected failures. No timings/token savings extrapolated from tests.
- Scope: engineering/adoption review; not an exhaustive security audit or a comparative productivity benchmark. Only this research document was added to field-kit.
