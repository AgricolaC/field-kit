#!/bin/bash
# Test harness for ask-subagent.sh: spawns run from an approved plan file.
# Every unplanned, malformed or mismatched spawn must ask; only a spawn that
# matches a plan the user already approved may proceed.

export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"

GATE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)/ask-subagent.sh"
FIELD_KIT_STATE=$(mktemp -d)
export FIELD_KIT_STATE
trap 'rm -rf "$FIELD_KIT_STATE"' EXIT
pass=0
fail=0

ok() { pass=$((pass + 1)); }
bad() { echo "FAIL [$1] $2"; fail=$((fail + 1)); }

# Claude Code pre: expect "ask" (with a reason containing $3) or "defer" (no output).
claude_pre() {
  local label="$1" stdin_data="$2" expected="$3" needle="${4:-plan}" rc=0 out
  out=$(printf '%s' "$stdin_data" | "$GATE" 2>&1) || rc=$?
  [ "$rc" -eq 0 ] || { bad "$label" "rc=$rc out=$out"; return; }
  if [ "$expected" = "defer" ]; then
    [ -z "$out" ] && ok || bad "$label" "expected no output, got: $out"
    return
  fi
  local decision reason
  decision=$(printf '%s' "$out" | jq -r '.hookSpecificOutput.permissionDecision // empty' 2>/dev/null)
  reason=$(printf '%s' "$out" | jq -r '.hookSpecificOutput.permissionDecisionReason // empty' 2>/dev/null)
  [ "$decision" = "ask" ] || { bad "$label" "expected ask, got: $out"; return; }
  [[ "$reason" == *"$needle"* ]] || { bad "$label" "reason lacks '$needle': $reason"; return; }
  ok
}

claude_post() { printf '%s' "$1" | "$GATE" post >/dev/null 2>&1; }

# Antigravity pre: expect the decision in $3.
agy_pre() {
  local label="$1" stdin_data="$2" expected="$3" rc=0 out decision
  out=$(printf '%s' "$stdin_data" | "$GATE" antigravity 2>&1) || rc=$?
  [ "$rc" -eq 0 ] || { bad "$label" "rc=$rc out=$out"; return; }
  decision=$(printf '%s' "$out" | jq -r '.decision // empty' 2>/dev/null)
  [ "$decision" = "$expected" ] && ok || bad "$label" "expected $expected, got: $out"
}

agy_post() { printf '%s' "$1" | "$GATE" antigravity post 2>/dev/null; }

write_plan() {
  mkdir -p "$FIELD_KIT_STATE/plans"
  cat > "$FIELD_KIT_STATE/plans/$1.json"
}

# --- no plan: every spawn tool asks, whatever the payload shape ---
claude_pre "Claude Agent tool" '{"tool_name":"Agent","tool_input":{"prompt":"do work"}}' ask
claude_pre "Claude Task tool" '{"tool_name":"Task","tool_input":{"prompt":"do work"}}' ask
claude_pre "T3 delegate_task" '{"tool_name":"mcp__t3-code__delegate_task","tool_input":{}}' ask
claude_pre "T3 t3_thread_launch" '{"tool_name":"mcp__t3-code__t3_thread_launch","tool_input":{}}' ask
claude_pre "T3 create_threads" '{"tool_name":"mcp__t3-code__create_threads","tool_input":{}}' ask
claude_pre "CamelCase toolName" '{"toolName":"Agent","input":{}}' ask
claude_pre "Plain name field" '{"name":"Task"}' ask
claude_pre "Malformed JSON" '{"tool_name":"Agent"' ask
claude_pre "Non-JSON raw text" 'some unstructured string' ask
claude_pre "Empty stdin" '' ask
claude_pre "JSON without tool name" '{"tool_input":{"key":"value"}}' ask
claude_pre "Tag for a missing plan" '{"tool_name":"Agent","tool_input":{"description":"x [plan:ghost/impl]"}}' ask "does not exist"

# --- a plan: first spawn asks with the plan, approval is recorded after it runs ---
write_plan feat <<'EOF'
{"id": "feat", "goal": "parser rewrite", "roles": [
  {"name": "impl", "model": "haiku", "max": 5, "write_scope": ["src/parser.py"], "deliverable": "diff and test output"},
  {"name": "scout", "model": "inherit", "max": 3, "write_scope": [], "deliverable": "file map"}]}
EOF
IMPL='{"tool_name":"Agent","tool_input":{"description":"parser [plan:feat/impl]","prompt":"go","model":"haiku"}}'
SCOUT='{"tool_name":"Agent","tool_input":{"description":"map [plan:feat/scout]","prompt":"look"}}'
claude_pre "Unapproved plan asks with summary" "$IMPL" ask "Approving this spawn approves plan 'feat'"
claude_pre "Unknown role asks" '{"tool_name":"Agent","tool_input":{"description":"[plan:feat/boss]","model":"haiku"}}' ask "no role 'boss'"
claude_pre "Wrong model asks" '{"tool_name":"Agent","tool_input":{"description":"[plan:feat/impl]","model":"opus"}}' ask "planned on haiku"
claude_pre "Missing model asks" '{"tool_name":"Agent","tool_input":{"description":"[plan:feat/impl]"}}' ask "inherits"
claude_pre "Two tags ask" '{"tool_name":"Agent","tool_input":{"description":"[plan:feat/impl] [plan:feat/scout]","model":"haiku"}}' ask "more than one"
claude_post "$IMPL"
claude_pre "Approved plan defers" "$IMPL" defer
claude_pre "Approved plan, inherit role defers" "$SCOUT" defer
claude_pre "Approved plan still checks model" '{"tool_name":"Agent","tool_input":{"description":"[plan:feat/scout]","model":"opus"}}' ask "planned on inherit"
claude_pre "Model alias matches full id" '{"tool_name":"Agent","tool_input":{"description":"[plan:feat/impl]","model":"claude-haiku-5-5"}}' defer

# --- an edited plan is a new plan ---
write_plan feat <<'EOF'
{"id": "feat", "goal": "parser rewrite", "roles": [
  {"name": "impl", "model": "haiku", "max": 5, "write_scope": ["src/"], "deliverable": "diff and test output"}]}
EOF
claude_pre "Edited plan asks again" "$IMPL" ask "Approving this spawn"

# --- an expired approval asks again ---
claude_post "$IMPL"
claude_pre "Fresh approval defers" "$IMPL" defer
for f in "$FIELD_KIT_STATE"/approvals/*; do touch -t 202001010000 "$f"; done
claude_pre "Expired approval asks" "$IMPL" ask "Approving this spawn"

# --- an incomplete plan asks and names what is missing ---
write_plan thin <<'EOF'
{"id": "thin", "roles": [{"name": "impl", "model": "haiku"}]}
EOF
claude_pre "Incomplete plan asks" '{"tool_name":"Agent","tool_input":{"description":"[plan:thin/impl]","model":"haiku"}}' ask "write_scope"

# --- a post for a spawn that never matched records nothing ---
before=$(ls "$FIELD_KIT_STATE/approvals" | wc -l)
claude_post '{"tool_name":"Agent","tool_input":{"description":"[plan:thin/impl]","model":"haiku"}}'
claude_post 'garbage'
after=$(ls "$FIELD_KIT_STATE/approvals" | wc -l)
[ "$before" -eq "$after" ] && ok || bad "Post without a valid plan" "approvals went from $before to $after"

# --- Antigravity: swarm add follows the plan; harmless actions pass; others ask ---
write_plan agy <<'EOF'
{"id": "agy", "roles": [{"name": "parser", "model": "inherit", "max": 4, "write_scope": ["src/parser.rs"], "deliverable": "diff"}]}
EOF
ADD='{"toolCall":{"name":"swarm","args":{"action":"\"add\"","name":"\"parser\"","brief":"\"own src/parser.rs [plan:agy/parser]\""}},"conversationId":"c1"}'
agy_pre "Antigravity unapproved add force-asks" "$ADD" force_ask
agy_pre "Antigravity add without plan force-asks" '{"toolCall":{"name":"swarm","args":{"action":"add","brief":"go"}}}' force_ask
agy_pre "Antigravity status allowed" '{"toolCall":{"name":"swarm","args":{"action":"status"}}}' allow
agy_pre "Antigravity kill asks" '{"toolCall":{"name":"swarm","args":{"action":"kill"}}}' force_ask
agy_pre "Antigravity model change asks" '{"toolCall":{"name":"swarm","args":{"action":"model","model":"flash"}}}' force_ask
agy_pre "Antigravity subagent tool force-asks" '{"toolCall":{"name":"invoke_subagent","args":{"prompt":"go"}}}' force_ask
agy_pre "Antigravity malformed force-asks" '{"toolCall":' force_ask
out=$(agy_post "$ADD")
[ "$out" = "{}" ] && ok || bad "Antigravity post prints {}" "got: $out"
agy_pre "Antigravity approved add allowed" "$ADD" allow
out=$(printf '%s' "$ADD" | "$GATE" 2>&1)
[ "$(printf '%s' "$out" | jq -r '.decision // empty' 2>/dev/null)" = "allow" ] && ok || bad "Auto-detected Antigravity payload" "got: $out"

# --- Antigravity invoke_subagent: a list of sub-agents, each with its own Model ---
write_plan inv <<'EOF2'
{"id": "inv", "roles": [
  {"name": "ingest", "model": "flash", "max": 6, "write_scope": ["notes/"], "deliverable": "md files"},
  {"name": "map", "model": "inherit", "max": 2, "write_scope": [], "deliverable": "source map"}]}
EOF2
INV_ONE='{"toolCall":{"name":"invoke_subagent","args":{"Subagents":[{"TypeName":"general","Role":"ingest","Prompt":"ingest [plan:inv/ingest]","Model":"flash"}]}}}'
INV_TWO='{"toolCall":{"name":"invoke_subagent","args":{"Subagents":"[{\"Role\":\"ingest\",\"Prompt\":\"a [plan:inv/ingest]\",\"Model\":\"gemini-flash\"},{\"Role\":\"map\",\"Prompt\":\"b [plan:inv/map]\",\"Model\":\"inherit\"}]"}}}'
agy_pre "invoke_subagent unapproved force-asks" "$INV_ONE" force_ask
agy_pre "invoke_subagent wrong model force-asks" '{"toolCall":{"name":"invoke_subagent","args":{"Subagents":[{"Prompt":"[plan:inv/ingest]","Model":"pro"}]}}}' force_ask
agy_pre "invoke_subagent one untagged entry force-asks" '{"toolCall":{"name":"invoke_subagent","args":{"Subagents":[{"Prompt":"[plan:inv/ingest]","Model":"flash"},{"Prompt":"no tag","Model":"flash"}]}}}' force_ask
agy_pre "invoke_subagent empty list force-asks" '{"toolCall":{"name":"invoke_subagent","args":{"Subagents":[]}}}' force_ask
agy_post "$INV_ONE" >/dev/null
agy_pre "invoke_subagent approved allowed" "$INV_ONE" allow
agy_pre "invoke_subagent two roles, encoded list, allowed" "$INV_TWO" allow
agy_pre "invoke_subagent explicit inherit vs flash role force-asks" '{"toolCall":{"name":"invoke_subagent","args":{"Subagents":[{"Prompt":"[plan:inv/ingest]","Model":"inherit"}]}}}' force_ask
agy_pre "define_subagent force-asks" '{"toolCall":{"name":"define_subagent","args":{"Name":"x"}}}' force_ask
agy_pre "manage_subagents force-asks" '{"toolCall":{"name":"manage_subagents","args":{"Action":"kill"}}}' force_ask
agy_pre "run_workflow force-asks" '{"toolCall":{"name":"run_workflow","args":{"Workflow":"x"}}}' force_ask
grep -q 'run_workflow' "$(dirname "$GATE")/../../../harness/antigravity/hooks.json" && ok || bad "hooks.json matches run_workflow" "matcher misses it"

# --- budgets: max per role, a plan-wide spawn budget, closed plans ---
write_plan cap <<'EOF2'
{"id": "cap", "budget": {"spawns": 3}, "roles": [
  {"name": "impl", "agent": "implementer", "model": "haiku", "effort": "high", "max": 2, "write_scope": ["src/a/"], "deliverable": "diff"},
  {"name": "rev", "agent": "reviewer", "model": "opus", "max": 2, "write_scope": [], "deliverable": "findings"}]}
EOF2
CAP_IMPL='{"tool_name":"Agent","tool_input":{"description":"[plan:cap/impl]","subagent_type":"core:implementer","model":"haiku","effort":"high"}}'
CAP_REV='{"tool_name":"Agent","tool_input":{"description":"[plan:cap/rev]","subagent_type":"reviewer","model":"opus"}}'
claude_pre "Summary shows agent, effort, max and budget" "$CAP_IMPL" ask "impl (implementer) on haiku/high x2"
claude_pre "Wrong agent type asks" '{"tool_name":"Agent","tool_input":{"description":"[plan:cap/impl]","subagent_type":"general-purpose","model":"haiku","effort":"high"}}' ask "planned as agent 'implementer'"
claude_pre "Missing agent type asks" '{"tool_name":"Agent","tool_input":{"description":"[plan:cap/impl]","model":"haiku","effort":"high"}}' ask "general-purpose"
claude_pre "Wrong effort asks" '{"tool_name":"Agent","tool_input":{"description":"[plan:cap/impl]","subagent_type":"core:implementer","model":"haiku","effort":"low"}}' ask "planned at effort high"
claude_pre "Missing effort asks" '{"tool_name":"Agent","tool_input":{"description":"[plan:cap/impl]","subagent_type":"core:implementer","model":"haiku"}}' ask "no effort"
claude_post "$CAP_IMPL"
claude_pre "Second impl within max defers" "$CAP_IMPL" defer
claude_post "$CAP_IMPL"
claude_pre "Third impl over max asks" "$CAP_IMPL" ask "used 2 of its 2"
claude_pre "Reviewer within role max defers" "$CAP_REV" defer
claude_post "$CAP_REV"
claude_pre "Plan budget exhausted asks" "$CAP_REV" ask "used 3 of its 3-spawn budget"
claude_pre "T3 effort in target.options is read" '{"tool_name":"mcp__t3-code__delegate_task","tool_input":{"task":"[plan:cap/impl]","target":{"model":"haiku","options":[{"id":"effort","value":"low"}]}}}' ask "asks for low"

write_plan overlap <<'EOF2'
{"id": "overlap", "roles": [
  {"name": "a", "model": "haiku", "write_scope": ["src/"], "deliverable": "x"},
  {"name": "b", "model": "haiku", "write_scope": ["src/parser.py"], "deliverable": "y"}]}
EOF2
claude_pre "Overlapping write scopes ask" '{"tool_name":"Agent","tool_input":{"description":"[plan:overlap/a]","model":"haiku"}}' ask "both write src/"

write_plan abs <<'EOF2'
{"id": "abs", "roles": [{"name": "a", "model": "haiku", "write_scope": ["/Users/x/src/"], "deliverable": "x"}]}
EOF2
claude_pre "Absolute write scope asks" '{"tool_name":"Agent","tool_input":{"description":"[plan:abs/a]","model":"haiku"}}' ask "relative to the repository root"

write_plan closed <<'EOF2'
{"id": "closed", "status": "done", "roles": [{"name": "a", "model": "haiku", "write_scope": [], "deliverable": "x"}]}
EOF2
claude_pre "Closed plan asks" '{"tool_name":"Agent","tool_input":{"description":"[plan:closed/a]","model":"haiku"}}' ask "marked done"

write_plan badagent <<'EOF2'
{"id": "badagent", "roles": [{"name": "a", "agent": "wizard", "model": "haiku", "write_scope": [], "deliverable": "x"}]}
EOF2
claude_pre "Unknown agent type in plan asks" '{"tool_name":"Agent","tool_input":{"description":"[plan:badagent/a]","model":"haiku"}}' ask "must be one of"

echo ""
echo "subagent-gate: passed: $pass, failed: $fail"
[ "$fail" -eq 0 ] || exit 1
