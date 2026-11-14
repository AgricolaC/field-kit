#!/bin/bash
# Sub-agent spawn gate.
# Requires explicit human approval before spawning sub-agents or delegating tasks.
# AGENTS.md: "Fail-closed sub-agent gate. Sub-agents are never spawned without asking."
#
# Used by:
#   Claude Code  plugins/core/hooks/hooks.json  PreToolUse
#
# stdin:  hook JSON with .tool_name / .toolName / .toolCall.name
# stdout: PreToolUse JSON with permissionDecision: "ask"
# exit:   0 (always; ask is a structured decision, not a hook crash)

export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"

ask_decision() {
  local tool_name="${1:-sub-agent tool}"
  local reason="Tool '${tool_name}' requires human approval. AGENTS.md requires human approval of a sub-agent plan (roles, write scopes, models, deliverables) before any delegated work begins."

  if command -v jq >/dev/null 2>&1; then
    jq -cn \
      --arg r "$reason" \
      '{
        hookSpecificOutput: {
          hookEventName: "PreToolUse",
          permissionDecision: "ask",
          permissionDecisionReason: $r
        },
        permissionDecision: "ask",
        permissionDecisionReason: $r
      }'
  else
    printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"%s"},"permissionDecision":"ask","permissionDecisionReason":"%s"}\n' "$reason" "$reason"
  fi
  exit 0
}

command -v jq >/dev/null 2>&1 || ask_decision "unknown (jq missing)"

INPUT=$(cat)

if [ -z "$INPUT" ]; then
  ask_decision "unknown (empty input)"
fi

TOOL=$(printf '%s' "$INPUT" | jq -r '
  .tool_name // .toolName // .toolCall.name // .tool_call.name // .name // empty
' 2>/dev/null) || TOOL=""

if [ -z "$TOOL" ]; then
  ask_decision "unknown"
else
  ask_decision "$TOOL"
fi
