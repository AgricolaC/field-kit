---
question: Does OpenFilm offer useful, well-engineered video capability alongside field-kit on a Plus-only budget?
date: 2026-10-19
verdict: Useful local video capability worth a bounded CLI/Studio trial; defer desktop agent integration and simultaneous editing.
evidence-floor: U
---

# Investigation: OpenFilm adversarial review

## Decision and retrieval contract

Decide whether to adopt, selectively borrow from, or defer OpenFilm. Compare a pinned public source revision with field-kit's current local studio capabilities. Carry forward the user's constraint: $20 ChatGPT Plus, no local models and no pay-as-you-go APIs. Inspect implementation, cost boundaries, tests and license; run safe isolated tests where feasible. Do not install global skills or apps, configure keys, launch paid generation or modify provider settings.

## Verdict

OpenFilm adds a real execution layer beyond field-kit's art-direction and prompt/deck compilation: editable HTML timelines, browser-drawn frames, local inspection and FFmpeg export. Its code-only workflow fits the user's budget far better than a persistent multi-agent fleet. It does not supply generated footage, voice or music through the user's Plus subscription: its media-provider integrations require separate keys.

The implementation is substantial and testable, but the advertised co-editing and validation promises have reproducible gaps. Trial the CLI/browser Studio beside the current agent, in a disposable project with one writer at a time. Defer the desktop agent layer: it forces broad permission modes and filters existing personal skills/MCPs. This is a complement to field-kit, not a replacement.

## Load-bearing claims

| Claim | Grade | Settling evidence |
|---|---|---|
| Local code-only rendering needs no paid generation service. | A | Original look/render functions executed against local HTML; valid 12-frame MP4 independently inspected with ffprobe. |
| Determinism and editable-file promises are fully enforced. | A: contradicted for tested cases | Corrupt image passes look; simultaneous saves lose an independent edit; undo misaddresses reordered tracks. |
| There is serious engineering beneath the product claims. | A facts, D quality judgment | Shared document/operation code, preservation tests, actual Chromium/media suites, CI on three OSes; concrete defects remain. |
| It adds useful capability at acceptable cost for this user. | A capability, D ROI | Local studio compiler produces briefs, not rendered videos; no paid-service rendering demonstrated. Actual repeated-use ROI remains unmeasured. |

Grades: A = pinned implementing source or direct executed evidence; B = accountable maintainer statement; D = inference; U = unresolved. All source references below were read on 2026-10-19 at commit `120193c63329c61ae2863dd681f6c5ed31b5a9bf`, whose package versions are 0.2.0.

## Evidence

### 1. What the product actually supplies

The top-level film is HTML describing tracks and clips; shot pages expose frame(t). Chromium draws those pages at requested times and FFmpeg encodes/mixes the result. The same files are also the editor's source of truth. This is a useful representation for typography, charts, animated explainers, interface demonstrations and editing supplied media. It does not imply free photorealistic footage generation.

The manual itself narrows the editing promise: elements meant to be editable should be DOM elements. Studio can manipulate a canvas/WebGL element, but it has no general semantic understanding of every object painted inside that canvas or of objects inside existing video footage. "Change anything" is broader than the implemented editing contract.

Source: [manual](https://github.com/openfilm/openfilm/blob/120193c63329c61ae2863dd681f6c5ed31b5a9bf/packages/openfilm/MANUAL.md), [renderer](https://github.com/openfilm/openfilm/blob/120193c63329c61ae2863dd681f6c5ed31b5a9bf/packages/openfilm/src/render.mjs), [timeline](https://github.com/openfilm/openfilm/blob/120193c63329c61ae2863dd681f6c5ed31b5a9bf/packages/openfilm/src/timeline.mjs).

Comparison with local field-kit:

| Need | field-kit now | OpenFilm adds |
|---|---|---|
| Creative direction and briefs | Style matrices, shot planning and prompt/deck compilation | A domain-specific execution manual and film skills |
| Animated composition | No equivalent integrated renderer demonstrated in studio plugin | HTML clip composition and deterministic-time browser host |
| Visual adjustment | Brief/source editing | Timeline and DOM-oriented visual editor |
| Export | Copy/paste briefs for other production tools | Local MP4, transparent formats and other export code |
| Paid generated media | Prompts for external tools | Optional direct provider adapters, still requiring keys |

Local evidence: [prompt-director](../../plugins/studio/skills/prompt-director/SKILL.md), [image-pipeline](../../plugins/studio/skills/image-pipeline/SKILL.md), [brief compiler](../../plugins/studio/scripts/lib/brief_compiler.py). This is a real capability difference, not merely another set of agent roles.

### 2. Budget fit

**A:** the CLI package declares one runtime dependency, pinned playwright-core 1.61.1. Node, Chromium and FFmpeg/ffprobe perform rendering. A local one-second HTML animation passed look and exported a valid MP4 without credentials, a model call or a generation service. ffprobe measured 320×180, 12 fps, 12 frames, duration 1.000000 seconds.

**A:** [provider selection](https://github.com/openfilm/openfilm/blob/120193c63329c61ae2863dd681f6c5ed31b5a9bf/packages/openfilm/studio/server/providers/index.mjs#L1-L75) requires a connected provider/key for each media-generation verb. [OpenAI provider](https://github.com/openfilm/openfilm/blob/120193c63329c61ae2863dd681f6c5ed31b5a9bf/packages/openfilm/studio/server/providers/openai.mjs#L40-L58) uses OPENAI_API_KEY and REST requests, not the desktop Codex login. Without connected services, get explicitly suggests code-made media or assets supplied by the person.

**D:** code authoring and visual iteration consume the coding agent's normal allowance; local frame encoding does not spend model tokens per frame. There is no inherent need for a persistent model-backed operator team. Repeated screenshot review and revision can still use substantial quota. [Official usage guidance](https://learn.chatgpt.com/docs/pricing#what-are-the-usage-limits-for-my-plan), read in this conversation on 2026-10-19, establishes that context, reasoning, tools and model choice affect allowance use. No per-video token estimate was measured here.

For this user's constraint, useful outputs are code-generated motion graphics and compositions of existing assets. Its provider integrations do not create a free soundtrack/footage pipeline.

### 3. Sound engineering choices

- **One document model and shared operations.** film-doc parsing/validation and pure operations are shared across server/editor. Stable clip IDs avoid confusing one clip with another when positions change.
- **Preservation rather than wholesale rewrites.** Film-document tests verify unchanged text, comments and untouched elements survive edits; invalid films are refused. Writes use temporary siblings and rename, with Windows busy-file retries.
- **Dedicated history.** The history repository lives under .film/history and preserves the film's dependency closure, including media stored outside ordinary Git blobs. It avoids changing the project's own .git and commits on explicit user action.
- **Real rendering tests.** Chromium/FFmpeg fixtures cover frame clocks, fonts/text, media timing, cancellation, failed encoders and multi-clip composition. These are executable tests, not solely mocks.
- **Cross-platform CI.** [.github/workflows/ci.yml](https://github.com/openfilm/openfilm/blob/120193c63329c61ae2863dd681f6c5ed31b5a9bf/.github/workflows/ci.yml#L13-L82) configures Linux/macOS/Windows tests, typechecking, browser/media prerequisites and package-content checks. Electron itself is not launched by those tests. This review inspected configuration, not the latest remote CI result.
- **Licensing and package boundary.** The repository is MIT. The CLI has a small dependency declaration; the optional Electron desktop has a much larger agent/framework dependency surface. "One runtime dependency" is not a claim that the whole desktop app is lightweight.

Source size at the pinned revision: packages/openfilm has 142 test files and 274 JS/TS source files totaling 83,039 lines under the measured extension filter; desktop has 36 test files and 120 source files totaling 23,116 lines. These are size observations, not test-case counts. Central UI components reach 4,548, 3,243 and 3,077 lines, which increases maintenance cost without itself proving bad behavior.

### 4. Desktop forces full-access modes and filters the existing toolkit

**A, high adoption concern; deliberate policy.** [local-agent-store.ts, lines 223–259](https://github.com/openfilm/openfilm/blob/120193c63329c61ae2863dd681f6c5ed31b5a9bf/apps/desktop/chat/src/state/local-agent-store.ts#L223-L259) forces Claude bypassPermissions and Codex agent-full-access, overrides saved mode preferences and removes plan/collaboration options from its menu. Other agent launch definitions use permissive flags and some automatically answer permission requests.

The comment's rationale is that actions can be undone. [History](https://github.com/openfilm/openfilm/blob/120193c63329c61ae2863dd681f6c5ed31b5a9bf/packages/openfilm/studio/server/history.mjs#L3-L17) covers film dependencies and explicit saved versions; it cannot undo arbitrary full-access commands, network effects or changes outside that closure. This rationale is not sufficient containment.

[agent-skills.mjs, lines 249–273](https://github.com/openfilm/openfilm/blob/120193c63329c61ae2863dd681f6c5ed31b5a9bf/apps/desktop/src/agent-skills.mjs#L249-L273) defaults personal skill and MCP allowlists to empty and disables discovered non-allowed entries for the session. Field-kit therefore needs explicit allowance rather than being assumed to remain available in desktop chats. These are session-local overrides, not destructive global configuration changes. This review did not prove that field-kit's external command hook is bypassed.

Practical implication: evaluate the CLI/browser editor through the existing agent, retaining its current configuration, instead of adopting the desktop chat defaults.

### 5. Simultaneous independent saves lose acknowledged work

**A, reproduced correctness defect.** [film.mjs, lines 77–85](https://github.com/openfilm/openfilm/blob/120193c63329c61ae2863dd681f6c5ed31b5a9bf/packages/openfilm/studio/server/film.mjs#L77-L85) reads current text, applies operations and asynchronously writes it without a lock or final compare-and-swap. The base revision only influences the returned rebased flag. The server route invokes this directly; requests dispatch independently.

The probe supplied the same real base revision to two concurrent calls: move clip a to 2 seconds, and clip b to 3 seconds. Both calls resolved successfully. Reading the final film showed one independent edit missing in 10/10 pairs. No source mocking was used: the original exported functions operated on a temporary project. Atomic rename prevents torn files, not lost updates.

This tests concurrent server edits directly; an external agent write between the server read and rename is another possible race. Normal single-window edits are queued on that client, so the result should not be generalized to every sequential editing session.

Recommended correction: per-project server serialization plus a conflict/retry contract for external writers. A concurrent editor must not accept both writes while silently discarding one.

### 6. Undo can change the wrong track after another writer reorders it

**A, reproduced correctness defect.** [undo.ts, lines 72–84](https://github.com/openfilm/openfilm/blob/120193c63329c61ae2863dd681f6c5ed31b5a9bf/packages/openfilm/studio/ui/src/editor/undo.ts#L72-L84) turns track-flag changes into inverse operations carrying numeric track indices. use-film.ts line 120 stores those operations and lines 177–179 replay them later, without resolving the track again against the new film.

Probe: a starts unmuted, b starts muted. Mute a, let the agent swap the two tracks, then undo. Expected b stays muted and a becomes unmuted; actual b becomes unmuted and a remains muted. The immediate-undo control passed. This is a specific violation of the promise that undo preserves changes made meanwhile by an agent.

Recommended correction: retain stable track identity or resolve inverse operations against the current film by their surviving anchors; detect ambiguity instead of applying stale indices.

### 7. Validation and export can return successful outcomes for broken assets

**A, reproduced with actual Chromium/FFmpeg.** [timeline.mjs, lines 527–556](https://github.com/openfilm/openfilm/blob/120193c63329c61ae2863dd681f6c5ed31b5a9bf/packages/openfilm/src/timeline.mjs#L527-L556) swallows image decode errors and checks whether the file is missing, rather than whether it decoded. A file named bad.png containing plain text is served with HTTP 200 and accepted. The actual look result had ok:true and a successful repeated-frame check; its only warning was that every frame looked the same. No corrupt-image failure was reported.

Separately, a valid page with a missing decorative image exported an MP4 successfully. [render.mjs, lines 138–146](https://github.com/openfilm/openfilm/blob/120193c63329c61ae2863dd681f6c5ed31b5a9bf/packages/openfilm/src/render.mjs#L138-L146) puts recorded failures only in printable lines and does not set ok:false. The actual diagnostic included a 404, but the function resolved and created the file. The CLI sets a failing exit code only for ok:false; Studio's export caller discards the returned diagnostics before marking completion. Not every page error is ignored: thrown frame/encoder failures are separately handled and tested.

Recommended correction: distinguish fatal asset/page defects from tolerable diagnostics, propagate structured export warnings/failures through Studio, and fail inspection on undecodable media.

### 8. Determinism checking is sampled evidence

**A limitation, not itself a defect.** [look.mjs, lines 86–102](https://github.com/openfilm/openfilm/blob/120193c63329c61ae2863dd681f6c5ed31b5a9bf/packages/openfilm/src/look.mjs#L86-L102) normally checks 12 timestamps in two shuffled orders. shared.mjs lines 321–334 downsample approximately 8×8 and tolerate small differences. It does not prove every frame or independently loaded worker is identical. Random/load-dependent effects, external fonts/assets and GPU behavior can still affect reproducibility.

The renderer is a useful deterministic-time contract with a practical diagnostic, not a formal guarantee that arbitrary browser code produces identical pixels everywhere.

## Verification performed

Environment: Node 24.19.0, pinned playwright-core 1.61.1, cached Chromium/headless-shell revision 1228, installed FFmpeg 7.1, and a temporary ffprobe n4.4.1 binary from @ffprobe-installer/darwin-arm64 5.0.1. Install scripts were disabled; ffprobe's temporary binary was explicitly made executable. No global app/skill installation, credential configuration or paid/provider/model call was performed.

Original test commands used Node's built-in test runner with concurrency 1:

- Initial 11-file selection: film-doc, timeline, overrides, film, history, keys, look, render, host-clock, host, seekable. Result: 105 passed / 110 tests; four failures depended on missing ffprobe and one video-frame assertion also failed.
- After supplying ffprobe: timeline and seekable retest, 29/29 passed, no skips. The initial video-frame assertion passed on retest; record it as a transient observation, not a confirmed stable regression.
- Additional pure editor suites: ops, undo, film-clip-edits and dropped-overrides, 30/30 passed, no skips.

These are 140 distinct selected upstream tests with passing evidence after the media retest, not a full repository run. Initial sandbox attempts failed on loopback sockets/Chromium's macOS process integration; approved reruns enabled those local resources. Missing prerequisite and sandbox failures were not counted as product defects.

Independent probes imported original modules without changing them. Raw observations:

```text
CONTROL: immediate undo restores original track flags
REPRODUCED: undo after agent track reorder changes wrong track [["b",false],["a",true]]
REPRODUCED: 10/10 concurrent independent edit pairs lost a saved update, though both calls resolved
CONTROL: local-only HTML passed look and rendered a nonempty 320x180, 12-frame MP4
REPRODUCED: actual Chromium/ffmpeg render resolved successfully despite page/request failures
CORRUPT-IMAGE LOOK: ok:true, repeated-frame check succeeded
```

Temporary scripts/logs: /private/tmp/openfilm-editor-probes-20261019.*, /private/tmp/openfilm-render-probes-20261019.*, /private/tmp/openfilm-reviewed-tests-20261019.log, /private/tmp/openfilm-media-retest-20261019.log and /private/tmp/openfilm-editor-tests-20261019.log. The smoke MP4 is /private/tmp/openfilm-review-smoke-20261019.mp4. Those temporary files are not permanent repository assets.

The field-kit provenance scanner exited 1 with 0 critical, 1 high, 1 medium, 1 low and 1 info finding. npm-install/subprocess/network signals are expected in this application; these heuristic counts are not validated vulnerabilities. Structure/cost/usage layers were omitted because this is an application plus a small skill, not one installed Claude plugin with local usage history.

## Recommendation

**D:** Worth a bounded trial if the user actually wants motion graphics, launch clips, explainers or editing of existing media. Prefer the CLI and browser Studio beside the current Codex configuration. Use a pinned version and disposable project, keep human and agent writes sequential, save versions before substantial edits, and inspect the exported video manually instead of relying solely on a green look result.

Do not replace field-kit, install its skill globally, or adopt the desktop agent layer merely to try the renderer. Its runtime capability is the value; replacing a functioning agent environment adds unrelated integration risk. No adoption or skill promotion was performed by this review.

Compared with OpenRig, it offers a much more direct deliverable for this user's budget: a local rendered artifact, without requiring a model-backed organization. That is a qualitative fit judgment, not a measured ROI comparison. For generated cinematic footage, voice and music without supplied assets, the no-API constraint still limits the workflow.

## Unresolved

- Full-suite/build/typecheck and current remote CI results were not verified.
- Real Electron/ACP operation with the user's current Codex account was not launched.
- Desktop mode requests were verified in source; exact effective native permission enforcement remains adapter/version dependent.
- Long-film performance, GPU memory use, cross-machine pixel equivalence, professional NLE export round trips and creative output quality were not benchmarked.
- The static save-queue recovery path can remain rejected after both a failed edit and failed recovery GET; it was inspected but not reproduced through the actual React hook, so it is not one of the reproduced findings above.
- A bounded video-frame retry path can resolve without confirmed presentation; isolated source evidence exists, but stale exported pixels were not established here.

## Provenance

- Read date: 2026-10-19, Europe/Rome.
- Primary source: [openfilm/openfilm](https://github.com/openfilm/openfilm), commit `120193c63329c61ae2863dd681f6c5ed31b5a9bf`, committer timestamp 2026-10-18T18:44:41Z; package version 0.2.0.
- Retrieval: shallow clone into /private/tmp/field-kit-openfilm-review-20261019. Critical save, undo, permission, skill-filtering, corrupt-image and render-return slices independently re-opened through the GitHub file connector at that commit.
- Local baseline: field-kit working tree including pre-existing changes; reviewed studio skills and compiler directly. Only this report was added for the OpenFilm task.
- Derivations: tracked file/line counts, manifest/license inspection, selected upstream test output, actual HTML-to-MP4 smoke export and original-module failure probes. No paid generation, usage savings, per-video quota cost or long-term reliability was inferred from the test counts.
- Scope: engineering/adoption review, not an exhaustive security audit or paid video-quality benchmark.
