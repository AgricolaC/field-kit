# OpenFilm core port

This directory contains the rendering and inspection dependency closure adapted from OpenFilm at commit `120193c63329c61ae2863dd681f6c5ed31b5a9bf`. The upstream project is MIT licensed; the original license is included here and notices are recorded in `plugins/studio/NOTICE.md`. `UPSTREAM.json` maps all nine retained source files to their repository paths and SHA-256 hashes. Together they contain 3,612 upstream lines before adaptation.

The port keeps the film document parser, timeline, browser host, frame seeking, inspection and renderer. It leaves out the Studio editor, desktop agent, paid provider integrations, cloud storage and OpenFilm's home-directory media-link registry. Local files must be inside the film project.

Adaptations are concentrated at the browser, I/O and render boundaries:

- `film-runtime.mjs` resolves only the separately installed, pinned Playwright runtime.
- `host.mjs` defaults browser pages to offline mode, blocks service workers and WebSockets, refuses hidden project paths, and enables Chromium's sandbox.
- `shared.mjs` forces the local CLI path through the offline browser policy; `media-links.mjs` disables registry-based paths outside the project.
- `timeline.mjs` treats image decode failures and exhausted video-frame retries as errors.
- `render.mjs` fails when browser pages report failed resources and enforces CLI-supplied duration, pixel-area and frame limits.
- The CLI inspects before rendering, fingerprints visible project files, writes to a private temporary file, and publishes only after a successful render and unchanged-source check. Existing output is replaced only with `--force`.

The CLI caps exports at 120 seconds, 1,920×1,080 pixels of area and 7,200 frames. It permits one worker by default and at most two, with a 120-second default wall-clock limit. A user may explicitly raise that wall-clock limit to 600 seconds; the duration, dimensions and frame caps remain fixed.

This is for trusted local HTML authored or reviewed by the user. Chromium's sandbox and local-origin request controls reduce exposure, but this workflow is not an OS sandbox for hostile HTML. Review source pages before rendering and inspect the resulting video.
