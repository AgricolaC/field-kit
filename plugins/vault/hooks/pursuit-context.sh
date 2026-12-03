#!/bin/bash
# Announces an active pursuit at session start, so the pursuit skills stay
# reachable after being marked explicit-only.
#
# The pursuit skills need a PURSUIT.md to mean anything, so they should not
# compete for the router's attention in the sessions that do not have one.
# Explicit-only makes them free; this hook makes them findable in the sessions
# that do. The cost lands only where the condition holds.
#
# Used by:
#   Claude Code and Codex  plugins/vault/hooks/hooks.json   SessionStart
#   Antigravity            harness/antigravity/hooks.json   SessionStart (arg: antigravity)
# stdout:  context added to the session (or {} in Antigravity when there is no pursuit).
#
# FAIL-OPEN, deliberately. This is a signpost, not a guard. A guard that
# cannot verify must block; a signpost that cannot look must stay quiet
# rather than take the session down with it.

export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"

emit_quiet() {
  case " $* " in
    *" antigravity "*) printf '{}\n' ;;
  esac
  exit 0
}

# The event directory is authoritative; a desktop launcher need not start in
# the project. Claude's environment variable remains the empty-input fallback.
root=$(python3 -c '
import json, os, sys
try:
    raw = sys.stdin.read()
    event = json.loads(raw) if raw.strip() else {}
    root = event.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    if isinstance(root, str):
        print(root)
except (ValueError, AttributeError):
    pass
' 2>/dev/null)
[ -d "$root" ] || emit_quiet "$@"

# Bounded: an Obsidian vault is large, and this runs on every session start.
found=$(find "$root" -maxdepth 4 \
  \( -name .git -o -name node_modules -o -name .obsidian -o -name .trash \) -prune -o \
  -name PURSUIT.md -print 2>/dev/null | head -8)

[ -n "$found" ] || emit_quiet "$@"

count=$(printf '%s\n' "$found" | grep -c .)
msg=$(
  echo "Active pursuit${count:+$([ "$count" -gt 1 ] && echo 's')} in this project:"
  printf '%s\n' "$found" | sed "s|^$root/||; s|^|  |"
  cat <<'TXT'

The learning skill is explicit-only, so it will not be offered
automatically. Invoke it by name when the work calls for it:

  vault:learn               every learning task: daily session, tutor for a new topic, timed exam,
                            onboarding or decomposing a course, cards, GRE, language, interests
TXT
)

case " $* " in
  *" antigravity "*)
    python3 -c 'import json, sys; t = sys.stdin.read().strip(); print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": t, "metadata": {"user_markdown": t}}}]}))' <<<"$msg"
    ;;
  *)
    printf '%s\n' "$msg"
    ;;
esac
