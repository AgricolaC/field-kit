#!/usr/bin/env bash
# ---------------------------------------------------------------
# VENDORED: adapted from upstream; re-derive rather than patching blindly.
#   Source:    https://github.com/BarryThrill/design-measure
#   Path:      scripts/selftest.sh
#   Commit:    58a6a5f4414c944ad971b22a934ea88b9b206580  (2026-09-05)
#   Author:    Barry Aljawari <barry.aljawari@gmail.com>
#   License:   MIT
#   Adapted:   plugins/design/skills/design/scripts/selftest.sh: macOS gtimeout/Chrome fallbacks, local node_modules check, optional measure-composition skip, and help range moved past the provenance box
#   Deviation: 58 lines: macOS timeout/Chrome fallbacks, local node_modules check, optional measure-composition skip, and help range moved past the provenance box
# ---------------------------------------------------------------
# selftest.sh -- run every design script for real and report which ones work.
#
# WHY THIS EXISTS
#
# In one day, seven of these tools were found broken, and every one was found by accident --
# somebody happened to run it and noticed the output was wrong. The list is worth reading before
# trusting anything here again:
#
#   detect-ui-slop      required src/ and refused on app/ + components/, so it had NEVER run on
#                       the project it was written for; the failure read as a usage error
#   check-states        defaulted to focus only, so the checker written to catch missing hover
#                       and active states passed a page that had neither
#   check-states        no recipe called it at all for its first three hours
#   capture-motion      captured zero hover pairs and reported a full session, because the
#                       candidate list was capped before filtering for visibility
#   capture-motion      dismissed consent dialogs only, so newsletters and login prompts covered
#                       roughly half the frames of a capture
#   measure-composition reported one section for ten of ten sites: an assumption about where a
#                       page keeps its bands, and a number identical for every input
#   measure-type        returned single letters as font families on pages that split text per
#                       character, and guessed a body size on pages with no body text
#
# Every one of those was SILENT. The tool ran, exited zero, and printed a plausible number. That
# is the failure mode this file exists to catch: not a crash, but a green that means nothing.
#
# So this runs each script against a real target and checks the OUTPUT is sane, not merely that
# the exit code is zero. Run it after touching anything in this directory, and before handing
# these numbers to anyone.
#
#   selftest.sh [--project-root DIR] [--base-url URL] [--quick]
#
# --base-url is a running server for the checks that need one. Without it those are reported as
# SKIPPED rather than passed, because a check that could not run is not a check that passed.
#
# Exit: 0 all green · 1 something is broken · 3 could not run at all.

set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

ROOT="."
BASE=""
QUICK=0
while [ $# -gt 0 ]; do
  case "$1" in
    --project-root) ROOT="${2:-.}"; shift ;;
    --base-url) BASE="${2:-}"; shift ;;
    --quick) QUICK=1 ;;
    -h|--help) sed -n '12,46p' "$0"; exit 0 ;;
  esac
  shift
done
ROOT="$(cd "$ROOT" && pwd)" || exit 3

if ! command -v timeout >/dev/null 2>&1; then
  if command -v gtimeout >/dev/null 2>&1; then
    timeout() { gtimeout "$@"; }
  else
    timeout() { shift; "$@"; }
  fi
fi

if [ -z "${CHROME_PATH:-}" ]; then
  if [ -x "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ]; then
    export CHROME_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
  elif command -v chromium >/dev/null 2>&1; then
    export CHROME_PATH="$(command -v chromium)"
  elif command -v google-chrome >/dev/null 2>&1; then
    export CHROME_PATH="$(command -v google-chrome)"
  fi
fi

# Find a playwright-core anywhere sensible, so the harness does not depend on one project
# existing. Check local npm node_modules first, then pnpm structures and external projects.
if [ -d "$HERE/node_modules/playwright-core" ]; then
  PW_ROOT="$HERE"
elif [ -d "$ROOT/node_modules/playwright-core" ]; then
  PW_ROOT="$ROOT"
elif [ ! -d "$ROOT/node_modules" ] || ! ls -d "$ROOT"/node_modules/.pnpm/playwright-core@* >/dev/null 2>&1; then
  for cand in "$HOME"/Projects/*/; do
    if ls -d "$cand"node_modules/.pnpm/playwright-core@* >/dev/null 2>&1; then
      PW_ROOT="${cand%/}"
      break
    fi
  done
fi
PW_ROOT="${PW_ROOT:-$ROOT}"

# A tool that cannot run is not a tool that failed. These scripts exit 3 and say so; reading that
# as BROKEN sends somebody hunting a bug that is not there.
cannot_run() { printf '%s' "$1" | grep -qiE 'not found|cannot launch|could not run|ERR_MODULE_NOT_FOUND'; }

PASS=0; FAIL=0; SKIP=0
say()  { printf '%-22s %-7s %s\n' "$1" "$2" "${3:-}"; }
pass() { PASS=$((PASS+1)); say "$1" "ok" "${2:-}"; }
bad()  { FAIL=$((FAIL+1)); say "$1" "BROKEN" "${2:-}"; }
skip() { SKIP=$((SKIP+1)); say "$1" "skipped" "${2:-}"; }

# A target that always exists and always renders. Using a data: URL rather than a live site so
# the harness does not fail because someone else's server is down -- a self-test that depends on
# the internet reports the internet.
FIXTURE="$(mktemp -d)/fixture.html"
cat > "$FIXTURE" <<'HTML'
<!doctype html><meta charset="utf-8"><title>fixture</title>
<style>
 :root { --ink:#1a1a1a; --paper:#f7f9fb; }
 body { margin:0; background:var(--paper); color:var(--ink); font:16px/1.6 system-ui; }
 main { display:grid; }
 section { padding:48px 32px; }
 .wide { display:grid; grid-template-columns:1fr 2fr; gap:24px; }
 h1 { font-size:64px; line-height:1.15; margin:0 0 16px; }
 a { color:#b64b23; }
 a:hover { text-decoration:underline; color:#8f3a1b; }
 a:focus-visible { outline:2px solid #005f7c; outline-offset:3px; }
 a:active { transform:translateY(1px); }
 button { min-height:44px; padding:0 24px; background:#c75226; color:#fff; border:0;
          transition:background .3s ease; }
 button:hover { background:#a8441f; }
 button:focus-visible { outline:2px solid #005f7c; outline-offset:3px; }
 button:active { transform:scale(.98); }
</style>
<main>
  <section><h1>Fixture heading for the self test</h1>
    <p>This paragraph exists so that body size and measure have something to be read from, and it
    is deliberately longer than two hundred characters so the body detector has enough running
    text to report a size rather than reporting unknown.</p>
    <p><a href="#one">a link that changes on hover</a> and <button type="button">a button</button></p>
  </section>
  <section class="wide"><div><h2>Beside</h2><p>Left column with enough text to register as a
    distinct left edge for the composition measurement.</p></div>
    <div><p>Right column, starting at a different x, so the page has more than one edge and the
    measurement has something to distinguish.</p></div></section>
</main>
HTML
FIXTURE_URL="file://$FIXTURE"

echo "selftest: project-root $ROOT"
echo "selftest: fixture $FIXTURE"
[ -n "$BASE" ] && echo "selftest: base-url $BASE" || echo "selftest: no --base-url; server checks will be skipped"
echo

# ---- 1. every script starts and explains itself -----------------------------
# A script that cannot print its own usage is broken in a way that wastes an hour later.
for f in "$HERE"/*.sh "$HERE"/*.mjs; do
  n="$(basename "$f")"
  [ "$n" = "selftest.sh" ] && continue
  # Two questions, asked separately. A first version ran the .mjs files with no arguments and
  # then demanded usage text, so a tool with a perfectly good --help failed because it was never
  # asked.
  case "$f" in
    *.mjs) helpout="$(cd "$ROOT" && timeout 25 node "$f" --help 2>&1 || true)" ;;
    *)     helpout="$(cd "$ROOT" && timeout 25 "$f" --help 2>&1 || true)" ;;
  esac
  # A synopsis is "<name> " followed by an argument or a flag, in any order: `foo.mjs [x.css]
  # [options]` is as valid as `foo.sh [--flag]`. Requiring `[--` specifically failed a tool whose
  # first argument happens to be positional.
  if printf '%s' "$helpout" | grep -qiE 'usage|^[a-z-]+\.(sh|mjs) +[[<-]'; then
    pass "$n: --help"
  else
    bad "$n: --help" "no usage; first line: $(printf '%s' "$helpout" | head -n1 | cut -c1-56)"
  fi

  # And nothing may reach a third party because a name was typed. A documented LOCAL fallback --
  # check-contrast looking where the gate looks -- is correct and is not failed here.
  case "$f" in
    *collect-awards*|*measure-*|*capture-*)
      noargs="$(cd "$ROOT" && timeout 20 node "$f" 2>&1 || true)"
      if printf '%s' "$noargs" | grep -qiE 'page\(s\) of|fetching via|^https?://'; then
        bad "$n: no-args" "starts network work with no arguments"
      else
        pass "$n: no-args"
      fi
      ;;
  esac
done
echo

# ---- 3. the browser tools, against the fixture ------------------------------
# Each assertion targets the specific silent failure that tool has already had once.
if [ "$QUICK" = 1 ]; then
  skip "browser tools" "--quick"
else
  out="$(cd "$ROOT" && timeout 120 node "$HERE/check-states.mjs" "$FIXTURE_URL" --project-root "$PW_ROOT" 2>&1)"
  if cannot_run "$out"; then
    # One honest skip instead of ten identical failures blaming the tools.
    for c in "check-states: strict by default" "check-states: finds controls" \
             "measure-type: display size" "measure-type: body size" \
             "measure-composition: sections" "measure-composition: edges" \
             "measure-motion: transitions" "capture-motion: hover pairs" \
             "capture-motion: contact sheet"; do
      skip "$c" "no playwright-core found (npm i -D playwright-core in any project)"
    done
  else
  if printf '%s' "$out" | grep -q 'requiring: hover, focus, active'; then
    pass "check-states: strict by default"
  else
    bad "check-states: strict by default" "default is not all three states"
  fi
  # Assert the FACT (it found more than one control), not the sentence. The first version of
  # this matched a message that changed when the sweep became multi-page, so it failed on a
  # healthy tool -- a test pinned to wording fails the day the wording improves.
  found="$(printf '%s' "$out" | sed -n -E 's/.*  ([0-9]+) elements,.*/\1/p' | head -n1)"
  if [ "${found:-0}" -ge 2 ] 2>/dev/null; then
    pass "check-states: finds controls" "$found found"
  else
    bad "check-states: finds controls" "expected >= 2 on the fixture, got ${found:-none}"
  fi

  out="$(cd "$ROOT" && timeout 120 node "$HERE/measure-type.mjs" --urls "$FIXTURE_URL" --project-root "$PW_ROOT" 2>&1)"
  if printf '%s' "$out" | grep -qE 'display 64px'; then
    pass "measure-type: display size"
  else
    bad "measure-type: display size" "expected 64px, got: $(printf '%s' "$out" | grep -m1 display | cut -c1-50)"
  fi
  if printf '%s' "$out" | grep -qE 'body +16px'; then
    pass "measure-type: body size"
  else
    bad "measure-type: body size" "expected 16px, got: $(printf '%s' "$out" | grep -m1 '  body' | cut -c1-50)"
  fi

  if [ -f "$HERE/measure-composition.mjs" ]; then
    out="$(cd "$ROOT" && timeout 120 node "$HERE/measure-composition.mjs" --urls "$FIXTURE_URL" --project-root "$PW_ROOT" 2>&1)"
    sec="$(printf '%s' "$out" | sed -n -E 's/.*  ([0-9]+) sections.*/\1/p' | head -n1)"
    edg="$(printf '%s' "$out" | sed -n -E 's/.* ([0-9]+) left edges.*/\1/p' | head -n1)"
    if [ "${sec:-0}" -ge 2 ] 2>/dev/null; then
      pass "measure-composition: sections" "$sec found"
    else
      bad "measure-composition: sections" "expected >= 2, got ${sec:-none} -- the band-level bug"
    fi
    if [ "${edg:-0}" -ge 2 ] 2>/dev/null; then
      pass "measure-composition: edges" "$edg found"
    else
      bad "measure-composition: edges" "expected >= 2 on a two-column fixture, got ${edg:-none}"
    fi
  else
    skip "measure-composition" "omitted by policy (unreliable)"
  fi

  out="$(cd "$ROOT" && timeout 120 node "$HERE/measure-motion.mjs" --urls "$FIXTURE_URL" --project-root "$PW_ROOT" 2>&1)"
  if printf '%s' "$out" | grep -qE 'transitions on [1-9]'; then
    pass "measure-motion: transitions"
  else
    bad "measure-motion: transitions" "the fixture declares one and none was seen"
  fi

  CAP="$(mktemp -d)"
  out="$(cd "$ROOT" && timeout 180 node "$HERE/capture-motion.mjs" --urls "$FIXTURE_URL" --out "$CAP" \
        --project-root "$PW_ROOT" --hovers 2 --scroll-steps 2 --no-video 2>&1)"
  hov="$(ls "$CAP"/*/frames/ 2>/dev/null | grep -c 'hover-.*-hovered' || true)"
  if [ "${hov:-0}" -ge 1 ] 2>/dev/null; then
    pass "capture-motion: hover pairs" "$hov captured"
  else
    bad "capture-motion: hover pairs" "zero -- the filter-before-cap bug is back"
  fi
  if ls "$CAP"/*/contact.jpg >/dev/null 2>&1; then
    pass "capture-motion: contact sheet"
  else
    skip "capture-motion: contact sheet" "ffmpeg missing?"
  fi
  fi
fi
echo

# ---- this repository's own dependency ---------------------------------------
# node_modules is gitignored, so a fresh clone has the tools and not what they need. The failure
# then reads as a code problem rather than an install step.
if [ -f "$HERE/package.json" ]; then
  missing=""
  for dep in $(jq -r '.dependencies | keys[]' "$HERE/package.json" 2>/dev/null); do
    [ -d "$HERE/node_modules/$dep" ] || missing="$missing $dep"
  done
  if [ -z "$missing" ]; then
    pass "dependencies installed"
  else
    bad "dependencies installed" "missing:$missing -- run: (cd scripts && npm install)"
  fi
fi
echo

printf 'selftest: %d ok · %d broken · %d skipped\n' "$PASS" "$FAIL" "$SKIP"
if [ "$FAIL" -gt 0 ]; then
  echo 'selftest: something above is broken. A skipped check is not a passed check.'
  exit 1
fi
echo 'selftest: every check that could run, ran and returned a sane value.'
echo 'selftest: this proves the tools work. It says nothing about whether the design is good.'
exit 0
