#!/bin/bash
# Test harness for ask-subagent.sh.
# Asserts that sub-agent spawn tools and malformed payloads always receive
# permissionDecision == "ask" and exit 0 (fail-closed sub-agent gate).

export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"

GATE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)/ask-subagent.sh"
pass=0
fail=0

check_payload() {
  local label="$1"
  local stdin_data="$2"
  local expected_tool="$3"
  local rc=0 out="" decision="" event_name="" reason=""

  out=$(printf '%s' "$stdin_data" | "$GATE" 2>&1) || rc=$?

  if [ "$rc" -ne 0 ]; then
    echo "FAIL [$label] expected rc=0 got rc=$rc out=$out"
    fail=$((fail + 1))
    return
  fi

  if ! printf '%s' "$out" | jq empty 2>/dev/null; then
    echo "FAIL [$label] output is not valid JSON: $out"
    fail=$((fail + 1))
    return
  fi

  decision=$(printf '%s' "$out" | jq -r '.hookSpecificOutput.permissionDecision // .permissionDecision // empty')
  event_name=$(printf '%s' "$out" | jq -r '.hookSpecificOutput.hookEventName // empty')
  reason=$(printf '%s' "$out" | jq -r '.hookSpecificOutput.permissionDecisionReason // .permissionDecisionReason // empty')

  if [ "$decision" != "ask" ]; then
    echo "FAIL [$label] expected decision='ask' got '$decision'"
    fail=$((fail + 1))
    return
  fi

  if [ "$event_name" != "PreToolUse" ]; then
    echo "FAIL [$label] expected hookEventName='PreToolUse' got '$event_name'"
    fail=$((fail + 1))
    return
  fi

  if [[ "$reason" != *"AGENTS.md"* ]]; then
    echo "FAIL [$label] reason does not reference AGENTS.md: $reason"
    fail=$((fail + 1))
    return
  fi

  if [ -n "$expected_tool" ] && [[ "$reason" != *"$expected_tool"* ]]; then
    echo "FAIL [$label] reason does not name tool '$expected_tool': $reason"
    fail=$((fail + 1))
    return
  fi

  pass=$((pass + 1))
}

# --- required sub-agent spawn tools ---
check_payload "Claude Agent tool" '{"tool_name":"Agent","tool_input":{"prompt":"do work"}}' "Agent"
check_payload "Claude Task tool" '{"tool_name":"Task","tool_input":{"prompt":"do work"}}' "Task"
check_payload "T3 delegate_task" '{"tool_name":"mcp__t3-code__delegate_task","tool_input":{}}' "mcp__t3-code__delegate_task"
check_payload "T3 t3_thread_launch" '{"tool_name":"mcp__t3-code__t3_thread_launch","tool_input":{}}' "mcp__t3-code__t3_thread_launch"
check_payload "T3 create_threads" '{"tool_name":"mcp__t3-code__create_threads","tool_input":{}}' "mcp__t3-code__create_threads"

# --- alternative payload conventions ---
check_payload "CamelCase toolName" '{"toolName":"Agent","input":{}}' "Agent"
check_payload "Nested toolCall.name" '{"toolCall":{"name":"Agent","args":{}}}' "Agent"
check_payload "Plain name field" '{"name":"Task"}' "Task"

# --- fail-closed on unparseable / unexpected input ---
check_payload "Malformed JSON" '{"tool_name":"Agent"' ""
check_payload "Non-JSON raw text" 'some unstructured string' ""
check_payload "Empty stdin" '' ""
check_payload "JSON without tool name" '{"tool_input":{"key":"value"}}' "unknown"

echo ""
echo "subagent-gate: passed: $pass, failed: $fail"
[ "$fail" -eq 0 ] || exit 1
