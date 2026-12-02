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

# Antigravity pre: expect the decision in $3 (and optional reason substring in $4).
agy_pre() {
  local label="$1" stdin_data="$2" expected="$3" needle="${4:-}" rc=0 out decision reason
  out=$(printf '%s' "$stdin_data" | "$GATE" antigravity 2>&1) || rc=$?
  [ "$rc" -eq 0 ] || { bad "$label" "rc=$rc out=$out"; return; }
  decision=$(printf '%s' "$out" | jq -r '.decision // empty' 2>/dev/null)
  [ "$decision" = "$expected" ] || { bad "$label" "expected $expected, got: $out"; return; }
  if [ -n "$needle" ]; then
    reason=$(printf '%s' "$out" | jq -r '.reason // empty' 2>/dev/null)
    [[ "$reason" == *"$needle"* ]] || { bad "$label" "reason lacks '$needle': $reason"; return; }
  fi
  ok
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

# Flat single-object invoke_subagent schema (Antigravity native shape)
INV_FLAT_FLASH='{"toolCall":{"name":"invoke_subagent","args":{"TypeName":"research","Role":"Source Ingester","Prompt":"ingest [plan:inv/ingest]","Model":"flash"}}}'
INV_FLAT_INHERIT='{"toolCall":{"name":"invoke_subagent","args":{"TypeName":"research","Role":"Source Mapper","Prompt":"map [plan:inv/map]","Model":"inherit"}}}'
INV_FLAT_WRONG='{"toolCall":{"name":"invoke_subagent","args":{"TypeName":"research","Role":"Source Ingester","Prompt":"ingest [plan:inv/ingest]","Model":"pro"}}}'
INV_FLAT_EMPTY='{"toolCall":{"name":"invoke_subagent","args":{}}}'
agy_pre "invoke_subagent flat object approved allowed" "$INV_FLAT_FLASH" allow
agy_pre "invoke_subagent flat object inherit allowed" "$INV_FLAT_INHERIT" allow
agy_pre "invoke_subagent flat object wrong model force-asks" "$INV_FLAT_WRONG" force_ask "planned on flash"
agy_pre "invoke_subagent flat empty object force-asks" "$INV_FLAT_EMPTY" force_ask
agy_pre "define_subagent force-asks" '{"toolCall":{"name":"define_subagent","args":{"Name":"x"}}}' force_ask
agy_pre "manage_subagents force-asks" '{"toolCall":{"name":"manage_subagents","args":{"Action":"kill"}}}' force_ask
agy_pre "run_workflow force-asks" '{"toolCall":{"name":"run_workflow","args":{"Workflow":"x"}}}' force_ask
grep -q 'run_workflow' "$(dirname "$GATE")/../../../harness/antigravity/hooks.json" && ok || bad "hooks.json matches run_workflow" "matcher misses it"

# --- Antigravity + T3 Code: hooks.json matcher parity & call_mcp_tool / direct spawns ---
AGY_HOOKS="$(dirname "$GATE")/../../../harness/antigravity/hooks.json"
python3 - "$AGY_HOOKS" <<'PY' && ok || bad "antigravity hooks.json matches all T3 spawn forms" "matcher missing T3 spawn tools"
import json, re, sys
data = json.load(open(sys.argv[1]))
expected = [
    "swarm", "invoke_subagent", "run_workflow", "call_mcp_tool",
    "delegate_task", "t3_thread_launch", "create_threads",
    "mcp__t3-code__delegate_task", "mcp__t3-code__t3_thread_launch", "mcp__t3-code__create_threads",
    "mcp_t3-code_delegate_task", "mcp_t3-code_t3_thread_launch", "mcp_t3-code_create_threads",
    "mcp_t3_code_delegate_task", "mcp_t3_code_t3_thread_launch", "mcp_t3_code_create_threads",
    "t3-code:delegate_task", "t3-code:t3_thread_launch", "t3-code:create_threads",
]
for phase in ("PreToolUse", "PostToolUse"):
    matchers = [e["matcher"] for e in data["subagent-gate"][phase]]
    for tool in expected:
        if not any(re.fullmatch(m, tool) for m in matchers):
            print(f"{phase} misses {tool}", file=sys.stderr)
            sys.exit(1)
PY

# Non-spawn call_mcp_tool calls hand back to Antigravity ("ask"), never "allow"
agy_pre "call_mcp_tool t3_thread_read asks (never auto-allows)" '{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"t3-code","ToolName":"t3_thread_read","Arguments":{"threadId":"t1"}}}}' ask
agy_pre "call_mcp_tool t3_project_list asks" '{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"t3-code","ToolName":"t3_project_list","Arguments":{}}}}' ask
agy_pre "call_mcp_tool orchestrator_capabilities asks" '{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"t3-code","ToolName":"orchestrator_capabilities","Arguments":{}}}}' ask
agy_pre "call_mcp_tool schedule_task asks" '{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"t3-code","ToolName":"schedule_task","Arguments":{}}}}' ask
agy_pre "call_mcp_tool github create_pull_request asks" '{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"github","ToolName":"create_pull_request","Arguments":{}}}}' ask
agy_pre "call_mcp_tool aliased server delegate_task force-asks" '{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"t3code","ToolName":"delegate_task","Arguments":{"task":"no tag"}}}}' force_ask
agy_pre "call_mcp_tool other server delegate_task force-asks" '{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"github","ToolName":"delegate_task","Arguments":{}}}}' force_ask
agy_pre "call_mcp_tool prefixed ToolName without plan force-asks" '{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"t3-code","ToolName":"mcp__t3-code__delegate_task","Arguments":{"task":"no tag"}}}}' force_ask
agy_pre "call_mcp_tool missing ToolName force-asks" '{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"t3-code"}}}' force_ask
agy_pre "call_mcp_tool missing ServerName force-asks" '{"toolCall":{"name":"call_mcp_tool","args":{"ToolName":"t3_thread_read"}}}' force_ask

# Planned T3 spawns via call_mcp_tool and direct/prefixed tool names
write_plan t3agy <<'EOF2'
{"id": "t3agy", "budget": {"spawns": 4}, "roles": [
  {"name": "rev", "agent": "reviewer", "model": "gemini-4-argon", "effort": "high", "max": 2, "write_scope": [], "deliverable": "findings"},
  {"name": "impl", "agent": "implementer", "model": "gemini-4-argon", "effort": "high", "max": 2, "write_scope": ["README.md"], "deliverable": "diff"}]}
EOF2
T3_MCP_REV='{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"t3-code","ToolName":"delegate_task","Arguments":{"task":"Review [plan:t3agy/rev]","target":{"providerInstanceId":"antigravity","model":"gemini-4-argon","options":{"thinking_level":"high"}}}}}}'
T3_MCP_REV_STR='{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"t3-code","ToolName":"delegate_task","Arguments":"{\"task\":\"Review [plan:t3agy/rev]\",\"target\":{\"model\":\"gemini-4-argon\",\"options\":[{\"id\":\"thinking_level\",\"value\":\"high\"}]}}"}}}'
T3_MCP_BAD_MODEL='{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"t3-code","ToolName":"delegate_task","Arguments":{"task":"Review [plan:t3agy/rev]","target":{"model":"claude-opus","options":{"thinking_level":"high"}}}}}}'
T3_MCP_BAD_EFFORT='{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"t3-code","ToolName":"delegate_task","Arguments":{"task":"Review [plan:t3agy/rev]","target":{"model":"gemini-4-argon","options":{"thinking_level":"low"}}}}}}'
T3_MCP_NO_PLAN='{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"t3-code","ToolName":"delegate_task","Arguments":{"task":"Review without tag","target":{"model":"gemini-4-argon","options":{"thinking_level":"high"}}}}}}'
T3_MCP_BAD_ARGS='{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"t3-code","ToolName":"delegate_task","Arguments":"{not-json"}}}'

agy_pre "call_mcp_tool delegate_task no plan force-asks" "$T3_MCP_NO_PLAN" force_ask "names no plan"
agy_pre "call_mcp_tool delegate_task malformed Arguments force-asks" "$T3_MCP_BAD_ARGS" force_ask
agy_pre "call_mcp_tool delegate_task unapproved plan force-asks with summary" "$T3_MCP_REV" force_ask "Approving this spawn approves plan 't3agy'"
agy_pre "call_mcp_tool delegate_task wrong model force-asks" "$T3_MCP_BAD_MODEL" force_ask "planned on gemini-4-argon"
agy_pre "call_mcp_tool delegate_task wrong thinking_level force-asks" "$T3_MCP_BAD_EFFORT" force_ask "planned at effort high"
agy_post "$T3_MCP_REV" >/dev/null
agy_pre "call_mcp_tool delegate_task approved allowed" "$T3_MCP_REV" allow
agy_pre "call_mcp_tool delegate_task string Arguments + list options allowed" "$T3_MCP_REV_STR" allow

# t3_thread_launch via call_mcp_tool (uses modelSelection) and direct/prefixed tool names
T3_LAUNCH_OK='{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"t3-code","ToolName":"t3_thread_launch","Arguments":{"title":"Review","message":"[plan:t3agy/rev]","modelSelection":{"model":"gemini-4-argon","options":{"thinking_level":"high"}}}}}}'
T3_LAUNCH_WRONG='{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"t3-code","ToolName":"t3_thread_launch","Arguments":{"title":"Review","message":"[plan:t3agy/rev]","modelSelection":{"model":"flash","options":{"thinking_level":"high"}}}}}}'
agy_pre "call_mcp_tool t3_thread_launch approved allowed" "$T3_LAUNCH_OK" allow
agy_pre "call_mcp_tool t3_thread_launch wrong modelSelection.model force-asks" "$T3_LAUNCH_WRONG" force_ask "planned on gemini-4-argon"

# Direct and prefixed T3 tool names in Antigravity
T3_DIRECT='{"toolCall":{"name":"mcp__t3-code__delegate_task","args":{"task":"[plan:t3agy/impl]","target":{"model":"gemini-4-argon","options":{"thinking_level":"high"}}}}}'
T3_SINGLE_PREFIX='{"toolCall":{"name":"mcp_t3-code_delegate_task","args":{"task":"[plan:t3agy/impl]","target":{"model":"gemini-4-argon","options":{"thinking_level":"high"}}}}}'
T3_UNDERSCORE_PREFIX='{"toolCall":{"name":"mcp_t3_code_delegate_task","args":{"task":"[plan:t3agy/impl]","target":{"model":"gemini-4-argon","options":{"thinking_level":"high"}}}}}'
T3_COLON_PREFIX='{"toolCall":{"name":"t3-code:delegate_task","args":{"task":"[plan:t3agy/impl]","target":{"model":"gemini-4-argon","options":{"thinking_level":"high"}}}}}'
T3_BARE='{"toolCall":{"name":"delegate_task","args":{"task":"[plan:t3agy/impl]","target":{"model":"gemini-4-argon","options":{"thinking_level":"high"}}}}}'
agy_pre "Antigravity mcp__t3-code__delegate_task approved allowed" "$T3_DIRECT" allow
agy_pre "Antigravity mcp_t3-code_delegate_task approved allowed" "$T3_SINGLE_PREFIX" allow
agy_pre "Antigravity mcp_t3_code_delegate_task approved allowed" "$T3_UNDERSCORE_PREFIX" allow
agy_pre "Antigravity t3-code:delegate_task approved allowed" "$T3_COLON_PREFIX" allow
agy_pre "Antigravity bare delegate_task approved allowed" "$T3_BARE" allow
agy_pre "Antigravity bare delegate_task without plan force-asks" '{"toolCall":{"name":"delegate_task","args":{"task":"no tag"}}}' force_ask

# create_threads via call_mcp_tool and Claude Code checks each entry and counts against role/plan budget
claude_pre "Claude mcp__t3-code__create_threads checks list entries" '{"tool_name":"mcp__t3-code__create_threads","tool_input":{"threads":[{"prompt":"[plan:t3agy/impl]","target":{"model":"gemini-4-argon","options":{"thinking_level":"high"}}},{"prompt":"[plan:t3agy/impl]","target":{"model":"claude-opus","options":{"thinking_level":"high"}}}]}}' ask "planned on gemini-4-argon"
T3_THREADS_EMPTY='{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"t3-code","ToolName":"create_threads","Arguments":{"threads":[]}}}}'
T3_THREADS_UNTAGGED='{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"t3-code","ToolName":"create_threads","Arguments":{"threads":[{"prompt":"[plan:t3agy/impl]","target":{"model":"gemini-4-argon","options":{"thinking_level":"high"}}},{"prompt":"untagged","target":{"model":"gemini-4-argon","options":{"thinking_level":"high"}}}]}}}}'
T3_THREADS_TWO='{"toolCall":{"name":"call_mcp_tool","args":{"ServerName":"t3-code","ToolName":"create_threads","Arguments":{"threads":[{"prompt":"a [plan:t3agy/impl]","target":{"model":"gemini-4-argon","options":{"thinking_level":"high"}}},{"prompt":"b [plan:t3agy/impl]","target":{"model":"gemini-4-argon","options":{"thinking_level":"high"}}}]}}}}'
agy_pre "call_mcp_tool create_threads empty force-asks" "$T3_THREADS_EMPTY" force_ask
agy_pre "call_mcp_tool create_threads untagged entry force-asks" "$T3_THREADS_UNTAGGED" force_ask
agy_pre "call_mcp_tool create_threads two impls within max=2 allowed" "$T3_THREADS_TWO" allow
agy_post "$T3_THREADS_TWO" >/dev/null
agy_pre "call_mcp_tool delegate_task over role max force-asks" "$T3_DIRECT" force_ask "used 2 of its 2"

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
