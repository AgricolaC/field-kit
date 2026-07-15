#!/usr/bin/env bash
# check-artifact.sh <path-to-research.md>
# Exit 0 = the artifact is real. Exit 1 = REFUSE, with the reason on stderr.
#
# WHAT THIS ACTUALLY GUARDS AGAINST.
# Not "the cheap harness did bad research" — you cannot check that with grep, and pretending to
# would be theatre. It guards the failure you WILL NOT NOTICE: an artifact that is correctly
# SHAPED but empty of content. The template came back with its <placeholders> intact. Or four
# lines of "It works fine." You skim it, it has all the right headings, and you build a PRD on
# nothing.
#
# Law 2: a bug that flatters you survives longest. A research doc that LOOKS complete is the
# flattering artifact — it costs you nothing to accept and everything downstream.
set -uo pipefail

F="${1:-}"
ROOT="${2:-$PWD}"
[ -n "$F" ]   || { echo "REFUSE: no artifact path given. Usage: check-artifact.sh <path>" >&2; exit 1; }
[ -f "$F" ]   || { echo "REFUSE: artifact not found: $F" >&2
                   echo "        The cheap harness was supposed to write it. It didn't." >&2; exit 1; }
[ -s "$F" ]   || { echo "REFUSE: artifact is empty: $F" >&2; exit 1; }

problems=0

# 1. Unfilled template placeholders. The single most likely failure: the template round-trips
#    with its own instructions still sitting in it.
if grep -qE '<[a-z][^>]*>' "$F"; then
  echo "REFUSE: the template's <placeholders> are still in it — this is the template, not research." >&2
  grep -nE '<[a-z][^>]*>' "$F" | head -3 | sed 's/^/        /' >&2
  problems=$((problems + 1))
fi

# 2. Required structure. A research artifact that cannot say what question it answers is not
#    research; it is notes.
for want in "Question this research must answer" "Findings" "Constraints discovered"; do
  grep -qiF "$want" "$F" || { echo "REFUSE: missing required section: '$want'" >&2; problems=$((problems + 1)); }
done

# 3. Thinness. A real finding cites something — a file:line, a URL, a symbol. This is a floor,
#    not a quality bar: it cannot tell you the research is GOOD, only that it is not VACANT.
words=$(wc -w < "$F" | tr -d ' ')
if [ "$words" -lt 80 ]; then
  echo "REFUSE: artifact is $words words. That is a stub, not research." >&2
  echo "        If the question really was answerable in 80 words, it did not need a handoff." >&2
  problems=$((problems + 1))
fi

if ! grep -qE '[A-Za-z0-9_/.-]+\.[a-z]{1,4}:[0-9]+|https?://|\`[^\`]+\`' "$F"; then
  echo "REFUSE: no citations. Findings must point at a file:line, a URL, or a symbol." >&2
  echo "        Uncited findings are the cheap harness guessing, which is the one thing it" >&2
  echo "        must never be trusted to do." >&2
  problems=$((problems + 1))
fi

# 4. Resolvable repo-relative citations. The floor above proves a citation is PRESENT; it does
#    not prove it points at anything. A fabricated `src/loop.py:88` clears the floor. So every
#    repo-relative file:line cite (not absolute, not a URL) must resolve against $ROOT: the file
#    must exist and the line must be in range. This is a REJECTION filter — necessary, not
#    sufficient: it cannot tell whether a resolving line supports the claim, only that the
#    citation was not invented. Absolute paths and URLs are exempt (unverifiable offline).
bad_cites=""
while IFS= read -r cite; do
  [ -n "$cite" ] || continue
  cpath="${cite%:*}"
  cline=$((10#${cite##*:}))          # base-10, so :08 is not read as octal
  case "$cpath" in /*) continue ;; esac   # absolute path -> exempt
  if [ ! -f "$ROOT/$cpath" ]; then
    bad_cites="$bad_cites $cite (no such file)"
  elif [ "$cline" -lt 1 ] || [ "$cline" -gt "$(wc -l < "$ROOT/$cpath")" ]; then
    bad_cites="$bad_cites $cite (line out of range)"
  fi
done < <(sed -E 's#https?://[^[:space:]]*##g' "$F" \
         | grep -oE '[A-Za-z0-9_./-]+\.[a-z]{1,4}:[0-9]+')

if [ -n "$bad_cites" ]; then
  echo "REFUSE: cited file:line(s) do not resolve against the project root ($ROOT):" >&2
  echo "       $bad_cites" >&2
  echo "        A citation that points at nothing is the tell of a fabricated finding." >&2
  echo "        Repo-relative cites must exist; absolute paths and URLs are exempt." >&2
  problems=$((problems + 1))
fi

if [ "$problems" -gt 0 ]; then
  echo >&2
  echo "        $problems problem(s). Send it back to the cheap harness — do NOT write a PRD on this." >&2
  exit 1
fi

echo "PASS: '$F' is a real artifact ($words words, cited, all sections present)."
exit 0
