#!/bin/bash
# Test harness for guard-file-ops.sh / write_scope_guard.py.
# Covers Claude Code & Antigravity hook contracts, tool-name coverage,
# double-encoded args, always-active sensitive-read & protected-write denials,
# active role write_scope enforcement, symlink/traversal escapes, fail-closed
# behavior, and PostToolUse active-scope binding via subagent_gate.py.

export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"

HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)"
REPO_ROOT="$(CDPATH= cd -- "$HERE/../../.." && pwd -P)"
GUARD="$HERE/guard-file-ops.sh"
AGY_SYMLINK="$REPO_ROOT/harness/antigravity/hooks/guard-file-ops.sh"
SUBAGENT_GATE="$HERE/ask-subagent.sh"

TMP_BASE=$(mktemp -d)
FIELD_KIT_STATE="$TMP_BASE/state"
FAKE_HOME="$TMP_BASE/home"
export FIELD_KIT_STATE
export FIELD_KIT_HOME="$FAKE_HOME"
export HOME="$FAKE_HOME"
unset FIELD_KIT_PLAN_ROLE FIELD_KIT_REPO_ROOT
trap 'rm -rf "$TMP_BASE"' EXIT

mkdir -p "$FIELD_KIT_STATE/plans" "$FIELD_KIT_STATE/approvals" \
  "$FAKE_HOME/.config/gh" "$FAKE_HOME/.ssh" \
  "$FAKE_HOME/Vaults/Obsidian Vault/.understory/experiments/model-trials"
ln -s "$FAKE_HOME/Vaults/Obsidian Vault" "$FAKE_HOME/Documents_Vault_Target"
mkdir -p "$FAKE_HOME/Documents"
ln -s "$FAKE_HOME/Vaults/Obsidian Vault" "$FAKE_HOME/Documents/Obsidian Vault"

printf 'github.com:\n  oauth_token: gho_fake\n' > "$FAKE_HOME/.config/gh/hosts.yml"
printf 'github.com:\n  oauth_token: gho_fake\n' > "$FAKE_HOME/.config/gh/hosts.yaml"
printf '{"token":"secret"}\n' > "$FAKE_HOME/.config/gh/credentials.json"
printf 'git_protocol: https\n' > "$FAKE_HOME/.config/gh/config.yml"
printf 'PRIVATE KEY\n' > "$FAKE_HOME/.ssh/id_ed25519"
printf 'Host *\n' > "$FAKE_HOME/.ssh/config"
printf 'https://user:pass@github.com\n' > "$FAKE_HOME/.git-credentials"
printf 'machine github.com password secret\n' > "$FAKE_HOME/.netrc"
printf '{"keys":{"g1":2}}\n' > "$FAKE_HOME/Vaults/Obsidian Vault/.understory/experiments/model-trials/keys.json"

# Build a temp git-like repo + linked worktree for path/symlink tests
WORK_REPO="$TMP_BASE/repo"
mkdir -p "$WORK_REPO/.git/hooks" "$WORK_REPO/.git/worktrees/wt1/hooks" \
  "$WORK_REPO/plugins/foo/sub" "$WORK_REPO/plugins/foobar" "$WORK_REPO/docs" "$WORK_REPO/src"
touch "$WORK_REPO/.git/config" "$WORK_REPO/.git/hooks/pre-commit" \
  "$WORK_REPO/.git/worktrees/wt1/config" "$WORK_REPO/.git/worktrees/wt1/hooks/pre-commit"
printf 'readme\n' > "$WORK_REPO/README.md"
printf 'spec\n' > "$WORK_REPO/docs/spec.md"
printf 'foo\n' > "$WORK_REPO/plugins/foo/bar.py"
printf 'foobar\n' > "$WORK_REPO/plugins/foobar/baz.py"
printf 'secret\n' > "$WORK_REPO/src/secret.txt"
ln -s "$WORK_REPO/src/secret.txt" "$WORK_REPO/plugins/foo/escape.txt"
ln -s "$FAKE_HOME/Vaults/Obsidian Vault/.understory/experiments/model-trials/keys.json" "$WORK_REPO/docs/keys-link.json"

WT_DIR="$TMP_BASE/worktree-wt1"
mkdir -p "$WT_DIR/plugins/foo"
printf 'gitdir: %s\n' "$WORK_REPO/.git/worktrees/wt1" > "$WT_DIR/.git"
printf '%s\n' "$WORK_REPO/.git" > "$WORK_REPO/.git/worktrees/wt1/commondir"

# Standalone vault copy elsewhere
OTHER_VAULT="$TMP_BASE/other-vault/.understory/experiments/model-trials"
mkdir -p "$OTHER_VAULT"
printf '{"keys":{"k1":1}}\n' > "$OTHER_VAULT/keys.json"

pass=0
fail=0

ok() { pass=$((pass + 1)); }
bad() { echo "FAIL [$1] $2"; fail=$((fail + 1)); }

# Claude Code pre: expect "allow" (silent exit 0) or "deny" (permissionDecision == deny + optional substring)
claude_check() {
  local label="$1" stdin_data="$2" expected="$3" needle="${4:-}" rc=0 out decision reason
  out=$(printf '%s' "$stdin_data" | "$GUARD" claude 2>&1) || rc=$?
  [ "$rc" -eq 0 ] || { bad "$label" "rc=$rc out=$out"; return; }
  if [ "$expected" = "allow" ]; then
    [ -z "$out" ] && ok || bad "$label" "expected silent allow, got: $out"
    return
  fi
  decision=$(printf '%s' "$out" | jq -r '.hookSpecificOutput.permissionDecision // empty' 2>/dev/null)
  reason=$(printf '%s' "$out" | jq -r '.hookSpecificOutput.permissionDecisionReason // empty' 2>/dev/null)
  [ "$decision" = "deny" ] || { bad "$label" "expected deny, got: $out"; return; }
  if [ -n "$needle" ] && [[ "$reason" != *"$needle"* ]]; then
    bad "$label" "reason lacks '$needle': $reason"
    return
  fi
  ok
}

# Antigravity pre: expect "ask" (pass-through, NEVER "allow") or "deny" (reason substring optional)
agy_check() {
  local label="$1" stdin_data="$2" expected="$3" needle="${4:-}" guard_bin="${5:-$GUARD}" rc=0 out decision reason
  out=$(printf '%s' "$stdin_data" | "$guard_bin" antigravity 2>&1) || rc=$?
  [ "$rc" -eq 0 ] || { bad "$label" "rc=$rc out=$out"; return; }
  decision=$(printf '%s' "$out" | jq -r '.decision // empty' 2>/dev/null)
  [ "$decision" = "$expected" ] || { bad "$label" "expected $expected, got: $out"; return; }
  if [ -n "$needle" ]; then
    reason=$(printf '%s' "$out" | jq -r '.reason // empty' 2>/dev/null)
    [[ "$reason" == *"$needle"* ]] || { bad "$label" "reason lacks '$needle': $reason"; return; }
  fi
  ok
}

# --- 1. Non-matched tools pass through cleanly ---
claude_check "Claude Bash waves through" '{"tool_name":"Bash","tool_input":{"command":"ls"}}' allow
claude_check "Claude Glob waves through" '{"tool_name":"Glob","tool_input":{"pattern":"*.py"}}' allow
agy_check "Antigravity run_command gets ask (never allow)" '{"toolCall":{"name":"run_command","args":{"CommandLine":"ls"}}}' ask
agy_check "Antigravity search_web gets ask" '{"toolCall":{"name":"search_web","args":{"query":"test"}}}' ask

# --- 2. Symlink invocation & auto-detect ---
if [ -L "$AGY_SYMLINK" ] && [ -x "$AGY_SYMLINK" ]; then ok; else bad "Antigravity symlink exists and is executable" "$AGY_SYMLINK"; fi
agy_check "Invocation via Antigravity symlink works" "{\"toolCall\":{\"name\":\"read_file\",\"args\":{\"Path\":\"$WORK_REPO/README.md\"}}}" ask "" "$AGY_SYMLINK"

out=$(printf '%s' "{\"toolCall\":{\"name\":\"read_file\",\"args\":{\"Path\":\"$FAKE_HOME/.ssh/id_ed25519\"}}}" | "$GUARD" 2>&1)
[ "$(printf '%s' "$out" | jq -r '.decision // empty' 2>/dev/null)" = "deny" ] && ok || bad "Auto-detect Antigravity payload" "got: $out"

# --- 3. Fail-closed shell wrapper when write_scope_guard.py is missing ---
BROKEN_DIR="$TMP_BASE/broken-hook"
mkdir -p "$BROKEN_DIR"
cp "$GUARD" "$BROKEN_DIR/guard-file-ops.sh"
chmod +x "$BROKEN_DIR/guard-file-ops.sh"
out=$(printf '%s' '{"tool_name":"Write","tool_input":{"file_path":"/tmp/x"}}' | "$BROKEN_DIR/guard-file-ops.sh" claude 2>&1)
[ "$(printf '%s' "$out" | jq -r '.hookSpecificOutput.permissionDecision // empty' 2>/dev/null)" = "deny" ] && ok || bad "Missing python helper fails closed (claude)" "got: $out"
out=$(printf '%s' '{"toolCall":{"name":"write_file","args":{"Path":"/tmp/x"}}}' | "$BROKEN_DIR/guard-file-ops.sh" antigravity 2>&1)
[ "$(printf '%s' "$out" | jq -r '.decision // empty' 2>/dev/null)" = "deny" ] && ok || bad "Missing python helper fails closed (antigravity)" "got: $out"

# --- 4. Fail-closed on malformed JSON & missing/bad path args ---
claude_check "Malformed JSON denies" '{"tool_name":"Write"' deny
claude_check "Empty stdin denies" '' deny
claude_check "Non-JSON stdin denies" 'plain text' deny
claude_check "Missing tool name denies" '{"tool_input":{"file_path":"/tmp/x"}}' deny
claude_check "Write missing file_path denies" '{"tool_name":"Write","tool_input":{"content":"hi"}}' deny
claude_check "Read empty file_path denies" '{"tool_name":"Read","tool_input":{"file_path":"  "}}' deny
claude_check "Edit non-string file_path denies" '{"tool_name":"Edit","tool_input":{"file_path":123}}' deny
agy_check "Antigravity malformed JSON denies" '{"toolCall":' deny
agy_check "Antigravity missing TargetFile denies" '{"toolCall":{"name":"replace_file_content","args":{"Instruction":"x"}}}' deny
agy_check "Antigravity list Path denies" '{"toolCall":{"name":"write_file","args":{"Path":["/tmp/a"]}}}' deny
agy_check "Antigravity broken double-encoded path denies" '{"toolCall":{"name":"write_to_file","args":{"TargetFile":"\"unclosed"}}}' deny

# --- 5. All matched tool names + double-encoded Antigravity args (unbound) ---
claude_check "Claude Write normal file allowed" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$WORK_REPO/README.md\"}}" allow
claude_check "Claude Edit normal file allowed" "{\"tool_name\":\"Edit\",\"tool_input\":{\"file_path\":\"$WORK_REPO/README.md\"}}" allow
claude_check "Claude NotebookEdit notebook_path allowed" "{\"tool_name\":\"NotebookEdit\",\"tool_input\":{\"notebook_path\":\"$WORK_REPO/nb.ipynb\"}}" allow
claude_check "Claude Read normal file allowed" "{\"tool_name\":\"Read\",\"tool_input\":{\"file_path\":\"$WORK_REPO/README.md\"}}" allow
agy_check "Antigravity write_file allowed (ask)" "{\"toolCall\":{\"name\":\"write_file\",\"args\":{\"Path\":\"$WORK_REPO/README.md\"}}}" ask
agy_check "Antigravity edit_file allowed (ask)" "{\"toolCall\":{\"name\":\"edit_file\",\"args\":{\"Path\":\"$WORK_REPO/README.md\"}}}" ask
agy_check "Antigravity write_to_file allowed (ask)" "{\"toolCall\":{\"name\":\"write_to_file\",\"args\":{\"TargetFile\":\"$WORK_REPO/README.md\"}}}" ask
agy_check "Antigravity replace_file_content allowed (ask)" "{\"toolCall\":{\"name\":\"replace_file_content\",\"args\":{\"TargetFile\":\"$WORK_REPO/README.md\"}}}" ask
agy_check "Antigravity multi_replace_file_content allowed (ask)" "{\"toolCall\":{\"name\":\"multi_replace_file_content\",\"args\":{\"TargetFile\":\"$WORK_REPO/README.md\"}}}" ask
agy_check "Antigravity read_file allowed (ask)" "{\"toolCall\":{\"name\":\"read_file\",\"args\":{\"Path\":\"$WORK_REPO/README.md\"}}}" ask
agy_check "Antigravity view_file allowed (ask)" "{\"toolCall\":{\"name\":\"view_file\",\"args\":{\"AbsolutePath\":\"$WORK_REPO/README.md\"}}}" ask
agy_check "Antigravity client_view_file allowed (ask)" "{\"toolCall\":{\"name\":\"client_view_file\",\"args\":{\"AbsolutePath\":\"$WORK_REPO/README.md\"}}}" ask
agy_check "Antigravity double-encoded TargetFile allowed (ask)" "{\"toolCall\":{\"name\":\"replace_file_content\",\"args\":{\"TargetFile\":\"\\\"$WORK_REPO/README.md\\\"\"}}}" ask
agy_check "Antigravity double-encoded Path denied on sensitive file" "{\"toolCall\":{\"name\":\"read_file\",\"args\":{\"Path\":\"\\\"$FAKE_HOME/.ssh/id_ed25519\\\"\"}}}" deny

# --- 6. Always-active sensitive reads AND writes denied ---
claude_check "Deny Read ~/.config/gh/hosts.yml" "{\"tool_name\":\"Read\",\"tool_input\":{\"file_path\":\"$FAKE_HOME/.config/gh/hosts.yml\"}}" deny "sensitive"
claude_check "Deny Write ~/.config/gh/hosts.yml" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$FAKE_HOME/.config/gh/hosts.yml\"}}" deny "sensitive"
claude_check "Deny Read ~/.config/gh/hosts.yaml" "{\"tool_name\":\"Read\",\"tool_input\":{\"file_path\":\"$FAKE_HOME/.config/gh/hosts.yaml\"}}" deny
claude_check "Deny Read ~/.config/gh/credentials.json" "{\"tool_name\":\"Read\",\"tool_input\":{\"file_path\":\"$FAKE_HOME/.config/gh/credentials.json\"}}" deny
claude_check "Allow Read ~/.config/gh/config.yml" "{\"tool_name\":\"Read\",\"tool_input\":{\"file_path\":\"$FAKE_HOME/.config/gh/config.yml\"}}" allow
claude_check "Deny Read ~/.ssh/id_ed25519" "{\"tool_name\":\"Read\",\"tool_input\":{\"file_path\":\"$FAKE_HOME/.ssh/id_ed25519\"}}" deny
agy_check "Deny view_file ~/.ssh/config" "{\"toolCall\":{\"name\":\"view_file\",\"args\":{\"AbsolutePath\":\"$FAKE_HOME/.ssh/config\"}}}" deny
claude_check "Deny Read ~/.git-credentials" "{\"tool_name\":\"Read\",\"tool_input\":{\"file_path\":\"$FAKE_HOME/.git-credentials\"}}" deny
claude_check "Deny Read ~/.netrc" "{\"tool_name\":\"Read\",\"tool_input\":{\"file_path\":\"$FAKE_HOME/.netrc\"}}" deny
claude_check "Deny Read standalone keys.json" "{\"tool_name\":\"Read\",\"tool_input\":{\"file_path\":\"$OTHER_VAULT/keys.json\"}}" deny
claude_check "Deny Read Documents Obsidian Vault symlink keys.json" "{\"tool_name\":\"Read\",\"tool_input\":{\"file_path\":\"$FAKE_HOME/Documents/Obsidian Vault/.understory/experiments/model-trials/keys.json\"}}" deny
claude_check "Deny Read Vaults Obsidian Vault keys.json" "{\"tool_name\":\"Read\",\"tool_input\":{\"file_path\":\"$FAKE_HOME/Vaults/Obsidian Vault/.understory/experiments/model-trials/keys.json\"}}" deny
claude_check "Deny Read symlink inside repo pointing to keys.json" "{\"tool_name\":\"Read\",\"tool_input\":{\"file_path\":\"$WORK_REPO/docs/keys-link.json\"}}" deny
agy_check "Deny read_file tilde ~/.ssh/id_ed25519" '{"toolCall":{"name":"read_file","args":{"Path":"~/.ssh/id_ed25519"}}}' deny

# --- 7. Always-active protected writes denied (even unbound) ---
claude_check "Deny Write .git/hooks/pre-commit" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$WORK_REPO/.git/hooks/pre-commit\"}}" deny "protected"
claude_check "Deny Edit .git/config" "{\"tool_name\":\"Edit\",\"tool_input\":{\"file_path\":\"$WORK_REPO/.git/config\"}}" deny "protected"
agy_check "Deny replace_file_content .git/hooks/post-checkout" "{\"toolCall\":{\"name\":\"replace_file_content\",\"args\":{\"TargetFile\":\"$WORK_REPO/.git/hooks/post-checkout\"}}}" deny
claude_check "Allow Read .git/config" "{\"tool_name\":\"Read\",\"tool_input\":{\"file_path\":\"$WORK_REPO/.git/config\"}}" allow
claude_check "Deny Write linked worktree gitdir hooks" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$WORK_REPO/.git/worktrees/wt1/hooks/pre-commit\"},\"cwd\":\"$WT_DIR\"}" deny
claude_check "Deny Write linked worktree gitdir config" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$WORK_REPO/.git/worktrees/wt1/config\"},\"cwd\":\"$WT_DIR\"}" deny
claude_check "Deny Write \$STATE/plans/foo.json" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$FIELD_KIT_STATE/plans/foo.json\"}}" deny "protected"
claude_check "Deny Write \$STATE/approvals/abc" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$FIELD_KIT_STATE/approvals/abc\"}}" deny "protected"

# --- 8. Active role write_scope via FIELD_KIT_PLAN_ROLE ---
cat > "$FIELD_KIT_STATE/plans/plan-b.json" <<'EOF'
{
  "id": "plan-b",
  "goal": "test scopes",
  "roles": [
    {"name": "impl", "model": "haiku", "write_scope": ["plugins/foo/", "docs/spec.md"], "deliverable": "code"},
    {"name": "rev", "model": "opus", "write_scope": [], "deliverable": "review"}
  ]
}
EOF

export FIELD_KIT_PLAN_ROLE="plan-b/impl"
export FIELD_KIT_REPO_ROOT="$WORK_REPO"

claude_check "Scoped Write inside dir allowed" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$WORK_REPO/plugins/foo/bar.py\"}}" allow
claude_check "Scoped Edit exact file allowed" "{\"tool_name\":\"Edit\",\"tool_input\":{\"file_path\":\"$WORK_REPO/docs/spec.md\"}}" allow
agy_check "Scoped relative write_file anchored to cwd allowed" "{\"toolCall\":{\"name\":\"write_file\",\"args\":{\"Path\":\"plugins/foo/sub/new.py\"}},\"cwd\":\"$WORK_REPO\"}" ask
claude_check "Scoped Write outside scope denied" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$WORK_REPO/src/secret.txt\"}}" deny "plan-b/impl"
claude_check "Scoped Write prefix collision (/foo vs /foobar) denied" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$WORK_REPO/plugins/foobar/baz.py\"}}" deny "write_scope"
claude_check "Scoped Write ../ traversal denied" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$WORK_REPO/plugins/foo/../foobar/baz.py\"}}" deny
claude_check "Scoped Write symlink escaping outside scope denied" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$WORK_REPO/plugins/foo/escape.txt\"}}" deny
claude_check "Scoped Read outside write_scope still allowed" "{\"tool_name\":\"Read\",\"tool_input\":{\"file_path\":\"$WORK_REPO/src/secret.txt\"}}" allow

# Read-only role (write_scope: [])
export FIELD_KIT_PLAN_ROLE="plan-b/rev"
claude_check "Read-only role Write denied" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$WORK_REPO/plugins/foo/bar.py\"}}" deny "read-only"
agy_check "Read-only role write_to_file denied" "{\"toolCall\":{\"name\":\"write_to_file\",\"args\":{\"TargetFile\":\"$WORK_REPO/docs/spec.md\"}}}" deny "plan-b/rev"
claude_check "Read-only role Read normal file allowed" "{\"tool_name\":\"Read\",\"tool_input\":{\"file_path\":\"$WORK_REPO/plugins/foo/bar.py\"}}" allow
claude_check "Read-only role Read sensitive file denied" "{\"tool_name\":\"Read\",\"tool_input\":{\"file_path\":\"$FAKE_HOME/.config/gh/hosts.yml\"}}" deny

# Dangling / malformed binding fails closed
export FIELD_KIT_PLAN_ROLE="plan-b/nonexistent"
claude_check "Dangling role in FIELD_KIT_PLAN_ROLE denies" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$WORK_REPO/plugins/foo/bar.py\"}}" deny
export FIELD_KIT_PLAN_ROLE="missing-plan/impl"
claude_check "Missing plan in FIELD_KIT_PLAN_ROLE denies" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$WORK_REPO/plugins/foo/bar.py\"}}" deny
export FIELD_KIT_PLAN_ROLE="badformat"
claude_check "Malformed FIELD_KIT_PLAN_ROLE denies" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$WORK_REPO/plugins/foo/bar.py\"}}" deny

unset FIELD_KIT_PLAN_ROLE FIELD_KIT_REPO_ROOT

# --- 9. Active role write_scope via $STATE/active-scopes.json ---
python3 - "$FIELD_KIT_STATE" "$WORK_REPO" "$WT_DIR" <<'PY'
import json, os, sys, time
from pathlib import Path
state = Path(sys.argv[1])
repo = os.path.realpath(sys.argv[2])
wt = os.path.realpath(sys.argv[3])
now = time.time()
data = {
    "by_conversation": {
        "conv-impl": {"plan_id": "plan-b", "role": "impl", "repo_root": repo, "expires_at": now + 3600},
        "conv-expired": {"plan_id": "plan-b", "role": "rev", "repo_root": repo, "expires_at": now - 10},
    },
    "by_worktree": {
        wt: {"plan_id": "plan-b", "role": "impl", "repo_root": wt, "expires_at": now + 3600},
    },
}
(state / "active-scopes.json").write_text(json.dumps(data))
PY

agy_check "active-scopes by_conversation allows in-scope" "{\"toolCall\":{\"name\":\"write_file\",\"args\":{\"Path\":\"$WORK_REPO/plugins/foo/bar.py\"}},\"conversationId\":\"conv-impl\"}" ask
agy_check "active-scopes by_conversation denies out-of-scope" "{\"toolCall\":{\"name\":\"write_file\",\"args\":{\"Path\":\"$WORK_REPO/src/secret.txt\"}},\"conversationId\":\"conv-impl\"}" deny "plan-b/impl"
agy_check "active-scopes expired entry ignored (unbound)" "{\"toolCall\":{\"name\":\"write_file\",\"args\":{\"Path\":\"$WORK_REPO/src/secret.txt\"}},\"conversationId\":\"conv-expired\"}" ask
claude_check "active-scopes by_worktree allows in-scope (subdir cwd)" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$WT_DIR/plugins/foo/x.py\"},\"cwd\":\"$WT_DIR/plugins\"}" allow
claude_check "active-scopes by_worktree denies out-of-scope" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$WT_DIR/src/secret.txt\"},\"cwd\":\"$WT_DIR\"}" deny "plan-b/impl"

# Corrupt active-scopes.json fails closed
printf '{corrupt' > "$FIELD_KIT_STATE/active-scopes.json"
claude_check "Corrupt active-scopes.json fails closed" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$WORK_REPO/README.md\"}}" deny
rm -f "$FIELD_KIT_STATE/active-scopes.json"

# --- 10. End-to-end PostToolUse active-scopes recording via subagent_gate.py ---
POST_CLAUDE=$(jq -cn --arg wt "$WT_DIR" '{
  tool_name: "Agent",
  tool_input: {description: "do work [plan:plan-b/impl]", model: "haiku"},
  cwd: $wt,
  tool_response: {worktreePath: $wt, agentId: "a1"}
}')
printf '%s' "$POST_CLAUDE" | "$SUBAGENT_GATE" post >/dev/null 2>&1
[ -f "$FIELD_KIT_STATE/active-scopes.json" ] && ok || bad "PostToolUse writes active-scopes.json" "missing file"
claude_check "PostToolUse-recorded worktree scope blocks out-of-scope edit" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$WT_DIR/src/other.py\"},\"cwd\":\"$WT_DIR\"}" deny "plan-b/impl"
claude_check "PostToolUse-recorded worktree scope allows in-scope edit" "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$WT_DIR/plugins/foo/ok.py\"},\"cwd\":\"$WT_DIR\"}" allow

POST_AGY=$(jq -cn --arg repo "$WORK_REPO" '{
  toolCall: {name: "call_mcp_tool", args: {ServerName: "t3-code", ToolName: "delegate_task", Arguments: {task: "review [plan:plan-b/rev]", target: {model: "opus"}}}},
  conversationId: "parent-conv",
  cwd: $repo,
  toolResponse: {childThreadId: "child-thread-99"}
}')
agy_post_out=$(printf '%s' "$POST_AGY" | "$SUBAGENT_GATE" antigravity post 2>/dev/null)
[ "$agy_post_out" = "{}" ] && ok || bad "Antigravity PostToolUse still returns {}" "got: $agy_post_out"
agy_check "PostToolUse-recorded childThreadId blocks read-only edit" "{\"toolCall\":{\"name\":\"replace_file_content\",\"args\":{\"TargetFile\":\"$WORK_REPO/plugins/foo/bar.py\"}},\"conversationId\":\"child-thread-99\"}" deny "read-only"
agy_check "Parent conversationId was NOT bound by child spawn" "{\"toolCall\":{\"name\":\"replace_file_content\",\"args\":{\"TargetFile\":\"$WORK_REPO/src/secret.txt\"}},\"conversationId\":\"parent-conv\"}" ask

# --- 11. hooks.json matcher parity across Claude Code & Antigravity ---
python3 - "$REPO_ROOT/plugins/core/hooks/hooks.json" "$REPO_ROOT/harness/antigravity/hooks.json" <<'PY' && ok || bad "hooks.json file-ops matchers cover all required tools" "matcher mismatch"
import json, re, sys
claude = json.load(open(sys.argv[1]))
agy = json.load(open(sys.argv[2]))
claude_matchers = [
    e["matcher"] for e in claude["hooks"]["PreToolUse"]
    if any("guard-file-ops.sh" in h.get("command", "") for h in e.get("hooks", []))
]
for tool in ("Write", "Edit", "NotebookEdit", "Read", "Grep", "Glob"):
    if not any(re.fullmatch(m, tool) for m in claude_matchers):
        print(f"Claude missing {tool}", file=sys.stderr)
        sys.exit(1)
agy_matchers = [
    e["matcher"] for e in agy.get("file-ops-guard", {}).get("PreToolUse", [])
    if any("guard-file-ops.sh" in h.get("command", "") for h in e.get("hooks", []))
]
for tool in ("write_file", "edit_file", "write_to_file", "replace_file_content", "multi_replace_file_content", "read_file", "view_file", "client_view_file", "grep_search", "find_by_name"):
    if not any(re.fullmatch(m, tool) for m in agy_matchers):
        print(f"Antigravity missing {tool}", file=sys.stderr)
        sys.exit(1)
PY

# B2: .git pointer and .git/commondir denied
claude_check "B2: Write .git/commondir denied" \
  "{\"tool_name\":\"Write\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"file_path\":\"$WORK_REPO/.git/commondir\"}}" deny
claude_check "B2: Write .git pointer file denied" \
  "{\"tool_name\":\"Write\",\"cwd\":\"$WT_DIR\",\"tool_input\":{\"file_path\":\"$WT_DIR/.git\"}}" deny
claude_check "B2: Write worktree commondir denied" \
  "{\"tool_name\":\"Write\",\"cwd\":\"$WT_DIR\",\"tool_input\":{\"file_path\":\"$WORK_REPO/.git/worktrees/wt1/commondir\"}}" deny

# B4: Case-variant APFS bypasses denied
claude_check "B4: Read ~/.SSH/id_ed25519 denied" \
  "{\"tool_name\":\"Read\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"file_path\":\"$FAKE_HOME/.SSH/id_ed25519\"}}" deny
claude_check "B4: Read ~/.NETRC denied" \
  "{\"tool_name\":\"Read\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"file_path\":\"$FAKE_HOME/.NETRC\"}}" deny
claude_check "B4: Write .GIT/hooks/pre-commit denied" \
  "{\"tool_name\":\"Write\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"file_path\":\"$WORK_REPO/.GIT/hooks/pre-commit\"}}" deny
claude_check "B4: Write .git/Config denied" \
  "{\"tool_name\":\"Write\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"file_path\":\"$WORK_REPO/.git/Config\"}}" deny
claude_check "B4: Write STATE/PLANS/x.json denied" \
  "{\"tool_name\":\"Write\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"file_path\":\"$FIELD_KIT_STATE/PLANS/x.json\"}}" deny
claude_check "B4: Read KEYS.json denied" \
  "{\"tool_name\":\"Read\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"file_path\":\"$FAKE_HOME/Vaults/Obsidian Vault/.understory/experiments/model-trials/KEYS.json\"}}" deny

# B5: Claude Write whose content contains literal "toolCall" MUST emit Claude hookSpecificOutput deny
# Test both explicit claude arg and auto-detect (no arg)
claude_check "B5: Claude Write with toolCall in content emits Claude deny format" \
  "{\"tool_name\":\"Write\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"file_path\":\"$WORK_REPO/.git/hooks/pre-commit\",\"content\":\"example \\\"toolCall\\\" payload\"}}" deny
out=$(printf '%s' "{\"tool_name\":\"Write\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"file_path\":\"$WORK_REPO/.git/hooks/pre-commit\",\"content\":\"ends with \\\"toolCall\"}}" | "$GUARD" 2>&1)
[ "$(printf '%s' "$out" | jq -r '.hookSpecificOutput.permissionDecision // empty' 2>/dev/null)" = "deny" ] && ok || bad "B5: auto-detect Claude payload with toolCall in content" "got: $out"

# W5: Claude session_id also binds active-scopes.json
cat > "$FIELD_KIT_STATE/plans/plan-w5.json" <<JSON
{"plan":"plan-w5","roles":[{"name":"worker","write_scope":["plugins/foo/"]}]}
JSON
cat > "$FIELD_KIT_STATE/active-scopes.json" <<JSON
{"by_conversation":{"claude-sess-w5":{"plan_id":"plan-w5","role":"worker","repo_root":"$WORK_REPO","expires_at":$(($(date +%s) + 3600))}}}
JSON
claude_check "W5: Claude session_id binds active-scopes (in-scope allowed)" \
  "{\"session_id\":\"claude-sess-w5\",\"tool_name\":\"Write\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"file_path\":\"$WORK_REPO/plugins/foo/bar.py\"}}" allow
claude_check "W5: Claude session_id binds active-scopes (out-of-scope denied)" \
  "{\"session_id\":\"claude-sess-w5\",\"tool_name\":\"Write\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"file_path\":\"$WORK_REPO/src/secret.txt\"}}" deny
rm -f "$FIELD_KIT_STATE/active-scopes.json" "$FIELD_KIT_STATE/plans/plan-w5.json"

# W6 & N2: Grep/Glob/grep_search/find_by_name blocked on sensitive paths AND their parent dirs, allowed on repo/vault notes
claude_check "W6: Claude Grep in ~/.ssh denied" \
  "{\"tool_name\":\"Grep\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"path\":\"$FAKE_HOME/.ssh\",\"pattern\":\"PRIVATE\"}}" deny
claude_check "W6: Claude Grep in repo allowed" \
  "{\"tool_name\":\"Grep\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"path\":\"$WORK_REPO\",\"pattern\":\"hello\"}}" allow
claude_check "W6: Claude Glob in ~/.ssh denied" \
  "{\"tool_name\":\"Glob\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"path\":\"$FAKE_HOME/.ssh\",\"pattern\":\"*\"}}" deny
agy_check "W6: Antigravity grep_search in ~/.config/gh denied" \
  "{\"toolCall\":{\"name\":\"grep_search\",\"args\":{\"SearchPath\":\"$FAKE_HOME/.config/gh\",\"Query\":\"oauth\"}},\"cwd\":\"$WORK_REPO\"}" deny
agy_check "W6: Antigravity grep_search in repo returns ask" \
  "{\"toolCall\":{\"name\":\"grep_search\",\"args\":{\"SearchPath\":\"$WORK_REPO\",\"Query\":\"hello\"}},\"cwd\":\"$WORK_REPO\"}" ask
claude_check "N2: Claude Grep rooted at ~/.config denied" \
  "{\"tool_name\":\"Grep\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"path\":\"$FAKE_HOME/.config\",\"pattern\":\"oauth_token\"}}" deny
claude_check "N2: Claude Grep rooted at ~ denied" \
  "{\"tool_name\":\"Grep\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"path\":\"$FAKE_HOME\",\"glob\":\"**/.ssh/*\",\"pattern\":\"PRIVATE\"}}" deny
claude_check "N2: Claude Grep rooted at vault/.understory/experiments denied" \
  "{\"tool_name\":\"Grep\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"path\":\"$FAKE_HOME/Vaults/Obsidian Vault/.understory/experiments\",\"pattern\":\"keys\"}}" deny
claude_check "N2: Claude Grep rooted at scratch vault/.understory/experiments denied" \
  "{\"tool_name\":\"Grep\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"path\":\"$TMP_BASE/other-vault/.understory/experiments\",\"pattern\":\"keys\"}}" deny
claude_check "N2: Claude Grep rooted at scratch vault root with keys.json denied" \
  "{\"tool_name\":\"Grep\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"path\":\"$TMP_BASE/other-vault\",\"pattern\":\"keys\"}}" deny
agy_check "N2: Antigravity grep_search rooted at ~/.config denied" \
  "{\"toolCall\":{\"name\":\"grep_search\",\"args\":{\"SearchPath\":\"$FAKE_HOME/.config\",\"Query\":\"oauth\"}},\"cwd\":\"$WORK_REPO\"}" deny
mkdir -p "$FAKE_HOME/Vaults/Obsidian Vault/10_Literature" "$FAKE_HOME/Library/Caches/uv" "$FAKE_HOME/Downloads"
claude_check "N2: Claude Grep inside vault notes from non-vault cwd denied (ADR-0035)" \
  "{\"tool_name\":\"Grep\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"path\":\"$FAKE_HOME/Vaults/Obsidian Vault/10_Literature\",\"pattern\":\"hello\"}}" deny
claude_check "N2: Claude Grep inside vault notes from vault cwd allowed (ADR-0035)" \
  "{\"tool_name\":\"Grep\",\"cwd\":\"$FAKE_HOME/Vaults/Obsidian Vault\",\"tool_input\":{\"path\":\"$FAKE_HOME/Vaults/Obsidian Vault/10_Literature\",\"pattern\":\"hello\"}}" allow
claude_check "ADR-0035: Read ~/.aws/credentials denied" \
  "{\"tool_name\":\"Read\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"file_path\":\"$FAKE_HOME/.aws/credentials\"}}" deny
claude_check "ADR-0035: Read ~/Library/Cookies denied" \
  "{\"tool_name\":\"Read\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"file_path\":\"$FAKE_HOME/Library/Cookies/Cookies.binarycookies\"}}" deny
claude_check "ADR-0035: Read Chrome profile denied" \
  "{\"tool_name\":\"Read\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"file_path\":\"$FAKE_HOME/Library/Application Support/Google/Chrome/Default/Cookies\"}}" deny
claude_check "ADR-0035: Read ~/Library/Caches allowed" \
  "{\"tool_name\":\"Read\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"file_path\":\"$FAKE_HOME/Library/Caches/uv/index.json\"}}" allow
claude_check "ADR-0035: Read ~/Downloads allowed" \
  "{\"tool_name\":\"Read\",\"cwd\":\"$WORK_REPO\",\"tool_input\":{\"file_path\":\"$FAKE_HOME/Downloads/paper.pdf\"}}" allow

echo ""
echo "write-scope-guard: passed: $pass, failed: $fail"
[ "$fail" -eq 0 ] || exit 1
