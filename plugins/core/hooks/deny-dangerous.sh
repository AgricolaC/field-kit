#!/bin/bash
# Global agent command guard.
# Blocks catastrophic shell commands before agents run them.
# Denylist: dangerous-patterns.txt beside this script (one ERE regex per line).
#
# Used by:
#   Claude Code  ~/.claude/settings.json  PreToolUse (matcher Bash)
#   Codex        ~/.codex/hooks.json      PreToolUse (matcher Bash)
#   Cursor       ~/.cursor/hooks.json     beforeShellExecution (arg: cursor)
#   Antigravity  ~/.gemini/config/plugins/field-kit/hooks.json  PreToolUse (matcher run_command, arg: antigravity)
#
# stdin:  hook JSON. Claude/Codex put the command at .tool_input.command,
#         Cursor at .command, Antigravity at .toolCall.args.CommandLine.
# Block:  default mode       -> exit 2 + reason on stderr (Claude/Codex contract).
#         "cursor" mode      -> {"permission":"deny",...} JSON on stdout, exit 0.
#         "antigravity" mode -> {"decision":"deny","reason":...} JSON on stdout, exit 0.
# Allow:  default mode       -> exit 0, silent.
#         "cursor" mode      -> {"permission":"allow"} on stdout.
#         "antigravity" mode -> {"decision":"ask"} on stdout (never "allow": it auto-approves).

export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"

# Resolve the denylist next to this script, following symlinks, so installing
# the guard by symlink cannot separate it from the patterns it enforces.
src=$0
while [ -L "$src" ]; do
  dir=$(CDPATH= cd -- "$(dirname -- "$src")" && pwd -P)
  src=$(readlink "$src")
  case $src in /*) ;; *) src=$dir/$src ;; esac
done
here=$(CDPATH= cd -- "$(dirname -- "$src")" && pwd -P)
PATTERNS_FILE="${AGENT_GUARD_PATTERNS:-$here/dangerous-patterns.txt}"
MODE="${1:-exitcode}"

# Fast path: compiled Rust fk-guard binary (ADR-0040). Stamped repos without
# bin/fk-guard fall through to the standalone bash implementation below.
FK_GUARD="${FK_GUARD_BIN:-$here/../../../bin/fk-guard}"
if [ "${FK_GUARD_DISABLE:-0}" != "1" ] && [ -x "$FK_GUARD" ]; then
  AGENT_GUARD_PATTERNS="$PATTERNS_FILE" exec "$FK_GUARD" cmd "$MODE"
fi

allow() {
  if [ "$MODE" = "cursor" ]; then
    printf '{"permission":"allow"}\n'
  elif [ "$MODE" = "antigravity" ]; then
    # Antigravity has no "no opinion" answer, and "allow" auto-approves the
    # command past the user's own review setting. "ask" hands the decision
    # back to Antigravity's normal permission flow, which respects the
    # user's Always Allow grants.
    printf '{"decision":"ask"}\n'
  fi
  exit 0
}

# Fail closed. A guard that cannot read the command is not a guard, and staying
# silent about it is indistinguishable from protection. Every message below
# names the single repair, because a blocked session cannot run the repair
# itself -- a human has to type it in a terminal.
deny_broken() {
  if [ "$MODE" = "cursor" ]; then
    if command -v jq >/dev/null 2>&1; then
      jq -cn --arg m "$1" '{"permission":"deny","user_message":"Command guard is misconfigured and is blocking every command.","agent_message":$m}'
    else
      printf '{"permission":"deny","user_message":"Command guard is misconfigured and is blocking every command.","agent_message":"%s"}\n' "$1"
    fi
    exit 0
  elif [ "$MODE" = "antigravity" ]; then
    if command -v jq >/dev/null 2>&1; then
      jq -cn --arg r "$1" '{decision: "deny", reason: $r}'
    else
      printf '{"decision":"deny","reason":"%s"}\n' "$1"
    fi
    exit 0
  fi
  echo "$1" >&2
  exit 2
}

command -v jq >/dev/null 2>&1 || deny_broken "Command guard cannot inspect the command: jq is not on PATH. The guard fails closed, so every command stays blocked until a human runs 'brew install jq' in a terminal, or removes the deny-dangerous PreToolUse hook from ~/.claude/settings.json."

[ -f "$PATTERNS_FILE" ] || deny_broken "Command guard has no denylist at $PATTERNS_FILE. The guard fails closed, so every command stays blocked until dangerous-patterns.txt is restored beside deny-dangerous.sh, or the PreToolUse hook is removed from ~/.claude/settings.json."

INPUT=$(cat)

# Nothing on stdin is not a command to inspect. Allow, as today.
[ -z "$INPUT" ] && allow

# Auto-detect Antigravity harness mode if mode was not explicitly supplied
if [ "$MODE" = "exitcode" ]; then
  case "$INPUT" in
    *'"toolCall"'*|*'"tool_call"'*) MODE="antigravity" ;;
  esac
fi

# One pass: validate, classify, extract. Exit status carries the classification.
#   0 = command extracted (on stdout)   3 = no command key at all
#   4 = command key present but not a string or array
#   5 = input is not valid JSON
CMD=$(printf '%s' "$INPUT" | jq -r '
  (.toolCall.args.CommandLine // .toolCall.args.command // .toolCall.args.command_line
   // .tool_call.args.CommandLine // .tool_call.args.command
   // .tool_input.command // .toolInput.command // .command
   // .params.command // .input.command // .tool_input.input.command) as $raw
  | if   ($raw == null or $raw == "") then halt_error(3)
    elif ($raw | type) == "array"  then ($raw | map(tostring) | join(" "))
    elif ($raw | type) == "string" then $raw
    else halt_error(4) end
' 2>/dev/null) || jq_rc=$?
: "${jq_rc:=0}"

case $jq_rc in
  0) ;;
  3) # No command-bearing key. A non-Bash tool call, or a shape we do not know.
     # Only a tool that names itself and is not a shell command runner is safe to wave through.
     tool=$(printf '%s' "$INPUT" | jq -r '.toolCall.name // .tool_call.name // .tool_name // .toolName // .name // empty' 2>/dev/null)
     case $tool in
       ""|Bash|bash|shell|Shell|Terminal|run_command|exec|execute_command)
         deny_broken "Command guard could not find a command in this payload and cannot confirm it is a non-shell tool. The guard fails closed. If your harness nests the command somewhere new, add that path to the jq expression in deny-dangerous.sh." ;;
       *) allow ;;
     esac ;;
  4) deny_broken "Command guard found a command field that is neither a string nor an array. The guard fails closed. Inspect the payload your harness sends." ;;
  *) deny_broken "Command guard could not parse its input as JSON. The guard fails closed, so every command stays blocked until a human checks what the harness is sending, or removes the deny-dangerous PreToolUse hook from ~/.claude/settings.json." ;;
esac

[ -z "$CMD" ] && deny_broken "Command guard extracted an empty command. The guard fails closed."

# Fast path: collect active patterns in-shell (zero forks) and test once with grep -qEf.
# Only scan line-by-line on a match (to report the exact pattern) or regex error (fail closed).
ACTIVE_PATTERNS=""
while IFS= read -r pattern || [ -n "$pattern" ]; do
  case "$pattern" in ''|\#*) continue ;; esac
  if [ -z "$ACTIVE_PATTERNS" ]; then
    ACTIVE_PATTERNS="$pattern"
  else
    ACTIVE_PATTERNS="${ACTIVE_PATTERNS}"$'\n'"${pattern}"
  fi
done < "$PATTERNS_FILE"

if [ -n "$ACTIVE_PATTERNS" ]; then
  printf '%s\n' "$CMD" | grep -qEf <(printf '%s\n' "$ACTIVE_PATTERNS") 2>/dev/null
  fast_rc=$?
  if [ "$fast_rc" -eq 1 ]; then
    allow
  fi
fi

while IFS= read -r pattern || [ -n "$pattern" ]; do
  case "$pattern" in ''|\#*) continue ;; esac
  printf '%s\n' "$CMD" | grep -qE -- "$pattern" 2>/dev/null
  grep_rc=$?
  if [ "$grep_rc" -eq 0 ]; then
    if [ "$MODE" = "cursor" ]; then
      jq -cn --arg p "$pattern" --arg f "$PATTERNS_FILE" '{
        permission: "deny",
        user_message: "Command guard blocked a dangerous command.",
        agent_message: ("This command was blocked by the global dangerous-command guard (" + $f + "). Matched pattern: " + $p + ". Do not retry it or try to work around the guard; explain the block to the user instead.")
      }'
      exit 0
    elif [ "$MODE" = "antigravity" ]; then
      jq -cn --arg p "$pattern" --arg f "$PATTERNS_FILE" '{
        decision: "deny",
        reason: ("Blocked by the global dangerous-command guard (" + $f + "). Matched pattern: " + $p + ". Do not retry it or try to work around the guard; explain the block to the user instead.")
      }'
      exit 0
    fi
    echo "Blocked by the global dangerous-command guard ($PATTERNS_FILE). Matched pattern: $pattern. Do not retry it or try to work around the guard; explain the block to the user instead." >&2
    exit 2
  elif [ "$grep_rc" -ge 2 ]; then
    deny_broken "Command guard encountered an invalid regex in $PATTERNS_FILE: $pattern"
  fi
done < "$PATTERNS_FILE"

allow
