# Local films with field-kit

The port renders reviewed local HTML using Chromium and FFmpeg. It has no desktop chat, visual editor, provider keys or API generation.
It is intended for locally authored project code, not downloaded HTML of unknown trust. Request filtering is not an OS security sandbox.

## Commands

Resolve commands against the field-kit checkout when working in another repository.

```bash
bin/film doctor
bin/film setup
bin/film init /absolute/path/to/new-film
bin/film look /absolute/path/to/new-film
bin/film render /absolute/path/to/new-film --out /absolute/path/to/video.mp4
```

`doctor` prints JSON and exits 1 for missing prerequisites. It never installs them.
Node 22.18+, ffmpeg and ffprobe must be available. `setup` explicitly installs the integrity-locked Playwright 1.61.1
and its Chromium headless shell in a local runtime; it installs no OpenFilm package or agent configuration.
Runtime packages live under field-kit's ignored `.scratch/openfilm-runtime`. `FIELD_KIT_FILM_RUNTIME` selects a separate runtime.
An optional `bin` inside that runtime is added to the command's PATH, so local FFmpeg tools can be used without global changes.

`init` accepts only a new directory. `look` writes contact sheets to the project's `.film/cache/look`.
`render` inspects first, renders to a temporary sibling and publishes the MP4 only on success.
Existing outputs require explicit `--force`; failures leave the existing deliverable intact.
Flags: `--fps 1..60` (30), `--workers 1..2` (1), `--timeout 1..600` seconds (120).
The core port caps an export at 7,200 frames, 120 seconds, and 1,920×1,080 pixels of area. It defaults to one worker, permits at most two, and defaults to a 120-second wall-clock limit (up to 600 seconds when explicitly raised).
Exit codes: 0 success, 1 runtime/inspection failure, 2 invalid arguments or refused overwrite.

## Film and shot contract

The project contains `film.html`, shot pages and local media. Each section in film.html is a track; the first is on top.
Clips are iframe (shot page), img, video or audio. An iframe's source fragment selects a range, and `at` sets its start:

```html
<meta name="viewport" content="width=960,height=540">
<section><iframe id="title" src="scene.html#t=0,4" at="0"></iframe></section>
<section><audio src="assets/music.wav#t=0,4"></audio></section>
```

The shot page exposes `window.film = { duration: 4, frame(t) { /* draw all state */ } }`.
The host calls frame(t), including repeated and out-of-order times. Compute transforms, text and styles from t each time.
Do not start an animation loop or autoplay sound. A Promise returned by frame is awaited. An optional `ready` Promise
waits for local assets. Use `preserveDrawingBuffer: true` for WebGL. Keep sound on film.html tracks.

Load fonts, scripts, pictures and other media from inside the project; copy needed assets in first.
The host blocks other HTTP origins, WebSockets, service workers, hidden paths and outside-project media links.
Project symlinks are refused by the CLI. Media-generation services and remote skill downloads are absent.

Run look after edits and inspect its contact sheet. Corrupt image clips and recorded page/request errors fail closed.
The repeatability test samples times; it does not certify every pixel, visual quality or cross-machine GPU equivalence.
Check text clipping, timing and sound yourself. Human and agent edits should finish before rendering; publication refuses changed source metadata.

For new formats or unsupported options, extend the port with regression tests instead of running the upstream desktop or `npx latest` implicitly.

Source contract: OpenFilm commit `120193c63329c61ae2863dd681f6c5ed31b5a9bf`, MIT.
The local [port record](../../../scripts/lib/openfilm/PORT.md) names adaptations and verification.
