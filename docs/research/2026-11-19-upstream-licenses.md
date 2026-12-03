---
question: "For each upstream named in a shipped file under plugins/ but absent from NOTICE, what are its repository URL, SPDX license id, commit/date at which the LICENSE was read, quoted copyright holder line, and quoted redistribution notice requirement?"
date: 2026-11-19
verdict: "All five out-of-NOTICE upstreams found by the scoped grep carry OSI-approved permissive licenses (three MIT, two Apache-2.0) verified directly from each upstream repository's LICENSE file."
evidence-floor: A
---

# Upstream License Ledger (2026-11-19)

### Decision & Scope
- **Decision:** Identify the license, copyright holder, and redistribution notice requirements for every upstream named as a source by files under `plugins/` that is absent from root `NOTICE`, so `NOTICE` and file-level attribution can be brought into compliance.
- **Bounds:** Started from `grep -rlE 'K-Dense|impeccable|SuperiorByteWorks|i-have-adhd|deja-vu|Grafted from|Vendored from|Adapted from' plugins` and compared against `NOTICE`.
- **Evidence standard:** Primary sources only: each upstream repository's own `LICENSE` / `LICENSE.md` (and `NOTICE` / `NOTICE.md` where present) read at an explicit commit SHA on `2026-11-19` (Grade **A**).

### Load-Bearing Claims
| Upstream | License (SPDX) | Grade | Settling Source |
|---|---|---|---|
| K-Dense scientific-agent-skills | `MIT` | A | `K-Dense-AI/scientific-agent-skills` `LICENSE.md` (`ec59a29a`) + per-skill `SKILL.md` frontmatter |
| impeccable | `Apache-2.0` | A | `pbakaus/impeccable` `LICENSE` (`831cabee`, identical at HEAD `b49177d3`) |
| SuperiorByteWorks-LLC/agent-project | `Apache-2.0` | A | `SuperiorByteWorks-LLC/agent-project` `LICENSE` + `NOTICE` (`54b2b1e6`) |
| i-have-adhd | `MIT` | A | `ayghri/i-have-adhd` `LICENSE` (`1ecea199`) |
| deja-vu | `MIT` | A | `vishnujayvel/deja-vu` `LICENSE` (`5256e4e4`) |

### Grep Exclusions & Out-of-Bounds Notes
- **English-word false positives from grep (excluded):** `plugins/science-math/skills/uncertainty-and-units/references/plausibility-scales.md:5` and `plugins/science-math/skills/uncertainty-and-units/scripts/check_plausibility.py:7` use the adjective `"impeccable"` (`"dimensionally impeccable"`); neither names an upstream.
- **Prompt string literal match:** `plugins/science-viz/skills/scientific-slides/scripts/generate_slide_image_ai.py:190` matched `K-Dense` on `- Default author/presenter: "K-Dense" (use this unless another name is specified)` (inherited from upstream `K-Dense-AI/scientific-agent-skills` `skills/scientific-slides/scripts/generate_slide_image_ai.py`), rather than a provenance header naming K-Dense as a source.

---

### Removed upstreams (2026-11-21)
- The merge of `pulse-ready-tomorrow` into `main` dropped four sections because `main` (043f649, plugin consolidation) deleted every file that derived from them: `SuperiorByteWorks-LLC/agent-project` (`craft:markdown-mermaid-writing`), `vercel/vercel-plugin` (`web:react-best-practices`, `web:vercel-sandbox`), `vercel-labs/agent-skills` (`web:vercel-composition-patterns`) and `vercel-labs/openreview` (`web:nextjs`). Their full entries remain in this file at commit `ce6831b`. Re-add a section here, and to `NOTICE`, before any file derived from them ships again.
- File paths below were updated to the consolidated layout: `citation-management` lives in `research:literature-review`, Floom's `verify_quotes.py` moved to `plugins/research/skills/literature-review/scripts/`, and `design:adapt` and `science-viz` no longer exist.

## K-Dense scientific-agent-skills

repo: https://github.com/K-Dense-AI/scientific-agent-skills
license: MIT
read_at: ec59a29a03d5c40f73ab40878df04860bc00e876 (commit 2026-11-16T09:19:24Z; read 2026-11-19)
copyright: "Copyright (c) 2025 K-Dense Inc."
requires: "The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software."
files:
  - `plugins/research/skills/literature-review/SKILL.md:11`
  - `plugins/science-sim/skills/pybamm/SKILL.md:9`
  - `plugins/science-sim/skills/cantera/SKILL.md:9`
source: https://raw.githubusercontent.com/K-Dense-AI/scientific-agent-skills/ec59a29a03d5c40f73ab40878df04860bc00e876/LICENSE.md

### Evidence (Grade A)
- **Repository `LICENSE.md` (`ec59a29a03d5c40f73ab40878df04860bc00e876`):**
  ```text
  MIT License

  Copyright (c) 2025 K-Dense Inc.

  Permission is hereby granted, free of charge, to any person obtaining a copy
  of this software and associated documentation files (the "Software"), to deal
  in the Software without restriction, including without limitation the rights
  to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
  copies of the Software, and to permit persons to whom the Software is
  furnished to do so, subject to the following conditions:

  The above copyright notice and this permission notice shall be included in all
  copies or substantial portions of the Software.
  ```
- **Per-skill `SKILL.md` metadata verification (`ec59a29a03d5c40f73ab40878df04860bc00e876`):** Upstream `README.md` notes `"Each skill has its own license specified in the license metadata field within its SKILL.md file."` Verified each of the four grafted skills in `K-Dense-AI/scientific-agent-skills`:
  - `skills/citation-management/SKILL.md`: `license: MIT License`, `skill-author: K-Dense Inc.`
  - `skills/literature-review/SKILL.md`: `license: MIT license`, `skill-author: K-Dense Inc.`
  - `skills/pybamm/SKILL.md`: `license: MIT`, `skill-author: K-Dense Inc.`
  - `skills/cantera/SKILL.md`: `license: MIT`, `skill-author: K-Dense Inc.`
- **Notes:** No `NOTICE` file exists at repository root. Note also `plugins/science-viz/skills/scientific-slides/scripts/generate_slide_image_ai.py:190` contains the string `Default author/presenter: "K-Dense"` inherited from upstream `skills/scientific-slides/scripts/generate_slide_image_ai.py` (upstream `skills/scientific-slides/SKILL.md` also declares `license: MIT license`, `skill-author: K-Dense Inc.`).

---

## impeccable

repo: https://github.com/pbakaus/impeccable
license: Apache-2.0
read_at: 831cabee8b4bc1a2b66e5ae22003e9a19b57d464 (commit 2026-09-05T23:34:46Z; read 2026-11-19; also verified identical LICENSE at HEAD b49177d32788f2dc585c42831d845dacf1ebed2c)
copyright: "Copyright 2025 Paul Bakaus"
requires: "(a) You must give any other recipients of the Work or Derivative Works a copy of this License; and (b) You must cause any modified files to carry prominent notices stating that You changed the files; and (c) You must retain, in the Source form of any Derivative Works that You distribute, all copyright, patent, trademark, and attribution notices from the Source form of the Work, excluding those notices that do not pertain to any part of the Derivative Works; and (d) If the Work includes a \"NOTICE\" text file as part of its distribution, then any Derivative Works that You distribute must include a readable copy of the attribution notices contained within such NOTICE file, excluding those notices that do not pertain to any part of the Derivative Works, in at least one of the following places: within a NOTICE text file distributed as part of the Derivative Works; within the Source form or documentation, if provided along with the Derivative Works; or, within a display generated by the Derivative Works, if and wherever such third-party notices normally appear."
files:
  - `plugins/design/skills/design/references/craft-floor.md:3`
  - `plugins/design/skills/design/references/modes.md:2`
  - `plugins/design/skills/design/SKILL.md:7`
  - `plugins/design/skills/audit/SKILL.md:7`
  - `plugins/design/NOTICE.md:5-6`
source: https://raw.githubusercontent.com/pbakaus/impeccable/831cabee8b4bc1a2b66e5ae22003e9a19b57d464/LICENSE

### Evidence (Grade A)
- **Repository `LICENSE` (`831cabee8b4bc1a2b66e5ae22003e9a19b57d464`):**
  ```text
  Apache License
  Version 2.0, January 2004
  http://www.apache.org/licenses/
  ...
  4. Redistribution. You may reproduce and distribute copies of the
     Work or Derivative Works thereof in any medium, with or without
     modifications, and in Source or Object form, provided that You
     meet the following conditions:

     (a) You must give any other recipients of the Work or
         Derivative Works a copy of this License; and

     (b) You must cause any modified files to carry prominent notices
         stating that You changed the files; and

     (c) You must retain, in the Source form of any Derivative Works
         that You distribute, all copyright, patent, trademark, and
         attribution notices from the Source form of the Work,
         excluding those notices that do not pertain to any part of
         the Derivative Works; and

     (d) If the Work includes a "NOTICE" text file as part of its
         distribution, then any Derivative Works that You distribute must
         include a readable copy of the attribution notices contained
         within such NOTICE file, excluding those notices that do not
         pertain to any part of the Derivative Works, in at least one
         of the following places: within a NOTICE text file distributed
         as part of the Derivative Works; within the Source form or
         documentation, if provided along with the Derivative Works; or,
         within a display generated by the Derivative Works, if and
         wherever such third-party notices normally appear.
  ...
  Copyright 2025 Paul Bakaus
  ```
- **Upstream `NOTICE.md` (`831cabee8b4bc1a2b66e5ae22003e9a19b57d464`):** `https://raw.githubusercontent.com/pbakaus/impeccable/831cabee8b4bc1a2b66e5ae22003e9a19b57d464/NOTICE.md` exists and lists only `ehmo/platform-design-skills` (`MIT`) for `skill/reference/ios.md` and `skill/reference/android.md` (neither of which is among the files derived into `plugins/design/`).
- **Notes:** Currently recorded in `plugins/design/NOTICE.md:5-10` (with author `Paul Bakaus <paul.bakaus@gmail.com>`, commit `831cabee8b4bc1a2b66e5ae22003e9a19b57d464`, `v4.2.1`), but absent from root `NOTICE`.

---

## i-have-adhd

repo: https://github.com/ayghri/i-have-adhd
license: MIT
read_at: 1ecea1993b7fce257ffbd686c070948b5e07eda6 (commit 2026-10-11T16:03:54Z; read 2026-11-19)
copyright: "Copyright (c) 2026 Ayoub Ghriss"
requires: "The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software."
files:
  - `plugins/core/skills/action-first/SKILL.md:8`
source: https://raw.githubusercontent.com/ayghri/i-have-adhd/1ecea1993b7fce257ffbd686c070948b5e07eda6/LICENSE

### Evidence (Grade A)
- **Repository `LICENSE` (`1ecea1993b7fce257ffbd686c070948b5e07eda6`):**
  ```text
  MIT License

  Copyright (c) 2026 Ayoub Ghriss

  Permission is hereby granted, free of charge, to any person obtaining a copy
  of this software and associated documentation files (the "Software"), to deal
  in the Software without restriction, including without limitation the rights
  to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
  copies of the Software, and to permit persons to whom the Software is
  furnished to do so, subject to the following conditions:

  The above copyright notice and this permission notice shall be included in all
  copies or substantial portions of the Software.
  ```
- **Pinned-commit note:** `plugins/core/skills/action-first/SKILL.md:8` cites commit `9fa4b0d87fa83d1feaa1a78ee90181515bb56a7a`, which returned HTTP 404 on GitHub (`github.com/ayghri/i-have-adhd/commit/9fa4b0d87fa83d1feaa1a78ee90181515bb56a7a` and `raw.githubusercontent.com/ayghri/i-have-adhd/9fa4b0d87fa83d1feaa1a78ee90181515bb56a7a/LICENSE` both returned 404 on `2026-11-19`, consistent with upstream history rewrite). Verified at upstream `HEAD` `1ecea1993b7fce257ffbd686c070948b5e07eda6`.

---

## deja-vu

repo: https://github.com/vishnujayvel/deja-vu
license: MIT
read_at: 5256e4e426061087cb5e2d28996f409d3ee5f87c (commit 2026-09-29T02:49:31Z; read 2026-11-19)
copyright: "Copyright (c) 2026 Vishnu Jayavel"
requires: "The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software."
files:
  - `plugins/core/skills/brainstorming/references/prior-art.md:2`
source: https://raw.githubusercontent.com/vishnujayvel/deja-vu/5256e4e426061087cb5e2d28996f409d3ee5f87c/LICENSE

### Evidence (Grade A)
- **Repository `LICENSE` (`5256e4e426061087cb5e2d28996f409d3ee5f87c`):**
  ```text
  MIT License

  Copyright (c) 2026 Vishnu Jayavel

  Permission is hereby granted, free of charge, to any person obtaining a copy
  of this software and associated documentation files (the "Software"), to deal
  in the Software without restriction, including without limitation the rights
  to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
  copies of the Software, and to permit persons to whom the Software is
  furnished to do so, subject to the following conditions:

  The above copyright notice and this permission notice shall be included in all
  copies or substantial portions of the Software.
  ```
- **Pinned-commit note:** `plugins/core/skills/brainstorming/references/prior-art.md:2` cites commit `ad842c1e99d3e86c0c169b1a59296c09bc1ff4db`, which returned HTTP 404 on GitHub (`github.com/vishnujayvel/deja-vu/commit/ad842c1e99d3e86c0c169b1a59296c09bc1ff4db` and `raw.githubusercontent.com/vishnujayvel/deja-vu/ad842c1e99d3e86c0c169b1a59296c09bc1ff4db/LICENSE` both returned 404 on `2026-11-19`, consistent with upstream history rewrite). Verified at upstream `HEAD` `5256e4e426061087cb5e2d28996f409d3ee5f87c`.

---

### Added by the 2026-11-19 fact-check and coordinator

Fields below for tonone, design-measure, Floom and openfilm were read by the fact-check (Gemini 4 Argon). The two Vercel sections and the nextjs section were read by the coordinator with `curl` against the GitHub API and raw files on 2026-11-19.

## tonone-ai/tonone

repo: https://github.com/tonone-ai/tonone
license: MIT
read_at: 117b48ffd82ffc8429954da42f2bf062e84e1b26 (read 2026-11-19)
copyright: "Copyright (c) 2026 tonone-ai"
requires: "The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software."
files:
  - `plugins/meta/skills/plugin-review/SKILL.md:133`
  - `plugins/meta/skills/plugin-review/scripts/plugin_review.py:29`
source: https://raw.githubusercontent.com/tonone-ai/tonone/117b48ffd82ffc8429954da42f2bf062e84e1b26/LICENSE

## BarryThrill/design-measure

repo: https://github.com/BarryThrill/design-measure
license: MIT
read_at: 58a6a5f4414c944ad971b22a934ea88b9b206580
copyright: "Copyright (c) 2026 Barry Aljawari"
requires: "The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software."
files:
  - `plugins/design/NOTICE.md:12`
  - `plugins/design/skills/design/SKILL.md:8`
  - `plugins/design/skills/design/references/FINDINGS.md:2`
  - `plugins/design/skills/design/scripts/*.mjs:3` and `selftest.sh:3` (six files, `VENDORED:` headers)
source: https://raw.githubusercontent.com/BarryThrill/design-measure/58a6a5f4414c944ad971b22a934ea88b9b206580/LICENSE

## Floom autonomous-research

repo: per `plugins/research/NOTICE`
license: Apache-2.0
read_at: 1a3380eaffadc97d6cda117533379e28d9343caf
copyright: "Copyright 2026 Floom"
requires: "(a) You must give any other recipients of the Work or Derivative Works a copy of this License; [...] (c) You must retain, in the Source form of any Derivative Works that You distribute, all copyright, patent, trademark, and attribution notices from the Source form of the Work" (LICENSE §4, by reference to Apache-2.0)
files:
  - `plugins/research/skills/literature-review/scripts/verify_quotes.py:2`
  - `plugins/research/skills/literature-review/scripts/verify_quotes.LICENSE:1`
  - `plugins/research/NOTICE:1`
source: `plugins/research/skills/literature-review/scripts/verify_quotes.LICENSE` (the upstream LICENSE shipped beside the file)

## openfilm/openfilm

repo: https://github.com/openfilm/openfilm
license: MIT
read_at: 120193c63329c61ae2863dd681f6c5ed31b5a9bf
copyright: "Copyright (c) 2026 OpenFilm contributors"
requires: "The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software."
files:
  - `plugins/studio/scripts/lib/openfilm/PORT.md:3`
  - `plugins/studio/scripts/lib/openfilm/LICENSE:1`
  - `plugins/studio/NOTICE.md:1`
source: `plugins/studio/scripts/lib/openfilm/LICENSE` (the upstream LICENSE shipped beside the port)

## t3dotgg/tstack

repo: https://github.com/t3dotgg/tstack
license: MIT
read_at: 11e37a74d0a6868c121cd0910ab2b3bd9873b92a (read 2026-11-22)
copyright: "Copyright (c) 2026 Theo Browne"
requires: "The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software."
files:
  - `plugins/core/skills/delegate/SKILL.md`
  - `plugins/craft/skills/code-review/SKILL.md`
  - `plugins/craft/references/opening-a-pr.md`
  - `plugins/shelf/skills/pr-ops/`
source: https://raw.githubusercontent.com/t3dotgg/tstack/11e37a74d0a6868c121cd0910ab2b3bd9873b92a/LICENSE

## block/goose

repo: https://github.com/block/goose
license: Apache-2.0
read_at: 8c075f52d5142f95a274ff8e737705682dd3a7dc (read 2026-12-02)
copyright: "Copyright (c) Block, Inc. and Goose contributors"
requires: "Retain copyright notice, license text, and NOTICE attribution; note modifications in adapted files."
files:
  - `guards/fk-guard/src/egress.rs`
  - `guards/fk-guard/src/tool_monitor.rs`
  - `guards/fk-guard/src/stop_check.rs`
  - `plugins/core/hooks/dangerous-patterns.txt`
source: https://raw.githubusercontent.com/block/goose/8c075f52d5142f95a274ff8e737705682dd3a7dc/LICENSE

## anomalyco/opencode

repo: https://github.com/anomalyco/opencode
license: MIT
read_at: a389dc2635c324d79a757ce8dbbe6134b4aa051c (read 2026-12-02)
copyright: "Copyright (c) 2025 opencode"
requires: "The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software."
files:
  - `guards/fk-guard/src/shell_scan.rs`
source: https://raw.githubusercontent.com/anomalyco/opencode/a389dc2635c324d79a757ce8dbbe6134b4aa051c/LICENSE

## open-gsd/gsd-core

repo: https://github.com/open-gsd/gsd-core
license: MIT
read_at: 11ffcb53b888a85f49fd2a40339076ae911f77c3 (read 2026-12-03)
copyright: "Copyright (c) 2026 Open GSD"
requires: "The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software."
files:
  - `plugins/core/skills/delegate/scripts/plan_verify.py`
source: https://raw.githubusercontent.com/open-gsd/gsd-core/11ffcb53b888a85f49fd2a40339076ae911f77c3/LICENSE

## github/spec-kit

repo: https://github.com/github/spec-kit
license: MIT
read_at: 451edb8cbf4cb12cb2971b4de9a0c316ff1d22c9 (read 2026-12-03)
copyright: "Copyright GitHub, Inc."
requires: "The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software."
files:
  - `plugins/core/skills/delegate/scripts/plan_verify.py`
source: https://raw.githubusercontent.com/github/spec-kit/451edb8cbf4cb12cb2971b4de9a0c316ff1d22c9/LICENSE

## awslabs/aidlc-workflows

repo: https://github.com/awslabs/aidlc-workflows
license: MIT-0
read_at: 3fb90249cd072a51a4a7d3d96a53be5155459311 (read 2026-12-03)
copyright: "Copyright Amazon.com, Inc. or its affiliates."
requires: "No attribution required (MIT No Attribution); documented in NOTICE for provenance."
files:
  - `plugins/craft/skills/how/scripts/codekb`
  - `plugins/core/skills/flow/SKILL.md`
  - `plugins/core/skills/to-questionnaire/SKILL.md`
source: https://raw.githubusercontent.com/awslabs/aidlc-workflows/3fb90249cd072a51a4a7d3d96a53be5155459311/LICENSE

## Fission-AI/OpenSpec

repo: https://github.com/Fission-AI/OpenSpec
license: MIT
read_at: 7413e4142d8e1639f03dd718f654b771cc2b874d (read 2026-12-03)
copyright: "Copyright (c) 2025 FISSION AI INC"
requires: "The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software."
files:
  - `plugins/core/skills/writing-plans/scripts/delta-spec`
source: https://raw.githubusercontent.com/Fission-AI/OpenSpec/7413e4142d8e1639f03dd718f654b771cc2b874d/LICENSE

## gemini-cli-extensions/conductor

repo: https://github.com/gemini-cli-extensions/conductor
license: Apache-2.0
read_at: 6e8f9a860bcdd6a2c423473c12e745200688c633 (read 2026-12-03)
copyright: "Copyright 2026 Google LLC / Conductor contributors (Moisés Gana Obregón)"
requires: "Retain copyright notice, license text, and NOTICE attribution; note modifications in adapted files."
files:
  - `bin/fk-revert`
  - `plugins/core/skills/writing-plans/SKILL.md`
  - `plugins/core/agents/implementer.md`
source: https://raw.githubusercontent.com/gemini-cli-extensions/conductor/6e8f9a860bcdd6a2c423473c12e745200688c633/LICENSE

## obra/superpowers

repo: https://github.com/obra/superpowers
license: MIT
read_at: 22f0b463e7a5e579904dd6211a520321035526f7 (read 2026-12-03)
copyright: "Copyright (c) 2025 Jesse Vincent"
requires: "The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software."
files:
  - `plugins/craft/skills/code-review/SKILL.md`
  - `plugins/meta/skills/writing-skills/SKILL.md`
source: https://raw.githubusercontent.com/obra/superpowers/22f0b463e7a5e579904dd6211a520321035526f7/LICENSE
