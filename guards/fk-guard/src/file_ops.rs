//! PreToolUse file-operation guard (`fk-guard file-ops`).
//!
//! Full Rust parity with `plugins/core/hooks/write_scope_guard.py`:
//! 1. Sensitive-read/search/edit denials (~/.ssh, ~/.config/gh, ~/.aws, ~/.kube,
//!    ~/.gnupg, credential dotfiles, sensitive ~/Library stores, cross-vault
//!    Obsidian Vault access, and model-trials keys.json).
//! 2. Protected-write denials (.git pointer/dir, .git/{hooks,config,commondir,
//!    config.worktree,modules}, linked worktree gitdir/commondir, $STATE/{plans,
//!    approvals,active-scopes.json}).
//! 3. Plan-role `write_scope` enforcement via `$FIELD_KIT_PLAN_ROLE` or
//!    `$FIELD_KIT_STATE/active-scopes.json`.

use crate::payload::{
    detect_harness, expand_user_path, find_git_root, home_dir, is_case_insensitive_os,
    is_same_path, is_within, linked_git_dirs, norm_parts, realpath_lenient, resolve_cwd,
    state_dir, unquote_strict, Harness,
};
use serde_json::{json, Value};
use std::collections::HashSet;
use std::env;
use std::fs;
use std::path::{Component, Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

const EDIT_TOOLS: &[&str] = &[
    "write",
    "edit",
    "notebookedit",
    "write_file",
    "edit_file",
    "write_to_file",
    "replace_file_content",
    "multi_replace_file_content",
];
const READ_TOOLS: &[&str] = &["read", "read_file", "view_file", "client_view_file"];
const SEARCH_TOOLS: &[&str] = &["grep", "glob", "grep_search", "find_by_name"];

const PATH_KEYS: &[&str] = &[
    "file_path",
    "notebook_path",
    "targetfile",
    "target_file",
    "path",
    "absolute_path",
    "absolutepath",
];
const SEARCH_PATH_KEYS: &[&str] = &[
    "path",
    "searchpath",
    "search_path",
    "searchdirectory",
    "search_directory",
    "directory",
    "dir",
    "root",
];
const GH_SENSITIVE_MARKERS: &[&str] = &["host", "cred", "token", "secret", "auth"];
const PROTECTED_GIT_SUBPATHS: &[&str] = &[
    "hooks",
    "config",
    "commondir",
    "config.worktree",
    "modules",
    "gitdir",
];

const SEARCH_SENSITIVE_MARKERS: &[&str] = &[
    ".ssh",
    ".config/gh",
    ".git-credentials",
    ".netrc",
    ".aws",
    ".kube",
    ".gnupg",
    ".npmrc",
    ".pypirc",
    ".docker/config.json",
    "library/keychains",
    "library/cookies",
    "library/safari",
    "library/mail",
    "library/messages",
    "library/group containers",
    "library/containers",
    "library/application support/google/chrome",
    "library/application support/arc",
    "library/application support/firefox",
    "library/application support/bravesoftware",
    "library/application support/microsoft edge",
    "obsidian vault",
    "model-trials/keys.json",
];

const SENSITIVE_REL_PATHS: &[&[&str]] = &[
    &[".aws"],
    &[".kube"],
    &[".gnupg"],
    &[".docker", "config.json"],
    &["Library", "Keychains"],
    &["Library", "Cookies"],
    &["Library", "Safari"],
    &["Library", "Mail"],
    &["Library", "Messages"],
    &["Library", "Group Containers"],
    &["Library", "Containers"],
    &["Library", "Application Support", "Google", "Chrome"],
    &["Library", "Application Support", "Arc"],
    &["Library", "Application Support", "Firefox"],
    &["Library", "Application Support", "BraveSoftware"],
    &["Library", "Application Support", "Microsoft Edge"],
];

fn now_secs_f64() -> f64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs_f64())
        .unwrap_or(0.0)
}

fn parse_payload(raw: &str) -> Result<(String, Value, serde_json::Map<String, Value>), String> {
    if raw.trim().is_empty() {
        return Err("File-ops guard received empty hook input (fail closed).".to_string());
    }
    let val: Value = serde_json::from_str(raw)
        .map_err(|e| format!("File-ops guard received malformed hook JSON ({e})."))?;
    let map = val
        .as_object()
        .ok_or_else(|| "File-ops guard expected a JSON object on stdin.".to_string())?
        .clone();

    let (name, args) = if let Some(Value::Object(call)) =
        map.get("toolCall").or_else(|| map.get("tool_call"))
    {
        (
            call.get("name")
                .and_then(|v| v.as_str())
                .unwrap_or("")
                .trim()
                .to_string(),
            call.get("args").cloned().unwrap_or(Value::Null),
        )
    } else {
        let name = map
            .get("tool_name")
            .or_else(|| map.get("toolName"))
            .or_else(|| map.get("name"))
            .and_then(|v| v.as_str())
            .unwrap_or("")
            .trim()
            .to_string();
        let args = map
            .get("tool_input")
            .or_else(|| map.get("toolInput"))
            .or_else(|| map.get("input"))
            .cloned()
            .unwrap_or(Value::Null);
        (name, args)
    };

    if name.is_empty() {
        return Err("File-ops guard could not identify the tool name (fail closed).".to_string());
    }
    Ok((name, args, map))
}

fn join_path(cwd: &Path, raw_expanded: &Path) -> PathBuf {
    if raw_expanded.is_absolute() {
        realpath_lenient(raw_expanded)
    } else {
        realpath_lenient(&cwd.join(raw_expanded))
    }
}

fn extract_target_path(args: &Value, cwd: &Path) -> Result<PathBuf, String> {
    let map = args
        .as_object()
        .ok_or_else(|| "File-ops guard expected a JSON object for tool arguments.".to_string())?;

    let mut matches = Vec::new();
    for key in PATH_KEYS {
        for (k, v) in map {
            if k.to_ascii_lowercase() == *key && !v.is_null() {
                matches.push(unquote_strict(v)?);
            }
        }
    }
    if matches.is_empty() {
        return Err("File-ops guard found no target file path argument (fail closed).".to_string());
    }
    let resolved: Vec<PathBuf> = matches
        .iter()
        .map(|m| join_path(cwd, &expand_user_path(m)))
        .collect();
    let ci = is_case_insensitive_os();
    let unique: HashSet<Vec<String>> = resolved.iter().map(|r| norm_parts(r, ci)).collect();
    if unique.len() > 1 {
        return Err("File-ops guard found conflicting target path arguments (fail closed).".to_string());
    }
    Ok(resolved[0].clone())
}

fn extract_search_targets(args: &Value, cwd: &Path) -> Result<Vec<PathBuf>, String> {
    let map = args.as_object().ok_or_else(|| {
        "File-ops guard expected a JSON object for search tool arguments.".to_string()
    })?;
    let mut targets = Vec::new();
    for (k, v) in map {
        if SEARCH_PATH_KEYS.contains(&k.to_ascii_lowercase().as_str()) && !v.is_null() {
            let val = unquote_strict(v)?;
            targets.push(join_path(cwd, &expand_user_path(&val)));
        }
    }
    if targets.is_empty() {
        targets.push(cwd.to_path_buf());
    }
    for (k, v) in map {
        if matches!(k.to_ascii_lowercase().as_str(), "pattern" | "glob" | "query") {
            if let Value::String(raw) = v {
                let mut val = raw.trim().to_string();
                if val.starts_with('"') || val.starts_with('\'') {
                    if let Ok(decoded) = unquote_strict(v) {
                        val = decoded;
                    }
                }
                let lower = val.to_lowercase();
                if val.starts_with("~/")
                    || val.starts_with('/')
                    || SEARCH_SENSITIVE_MARKERS.iter().any(|m| lower.contains(m))
                {
                    if val.starts_with("~/") || val.starts_with('/') {
                        targets.push(realpath_lenient(&expand_user_path(&val)));
                    } else {
                        let base = targets[0].clone();
                        targets.push(realpath_lenient(&base.join(&val)));
                    }
                }
            }
        }
    }
    Ok(targets)
}

fn check_sensitive(target: &Path, is_search: bool, cwd: Option<&Path>) -> Result<(), String> {
    let home = home_dir();
    let ci = true;

    let ssh_real = realpath_lenient(&home.join(".ssh"));
    if is_within(target, &ssh_real, ci) || (is_search && is_within(&ssh_real, target, ci)) {
        return Err(format!(
            "Blocked access to sensitive SSH path '{}'.",
            target.display()
        ));
    }

    for name in [".git-credentials", ".netrc", ".npmrc", ".pypirc"] {
        let cred_real = realpath_lenient(&home.join(name));
        if is_within(target, &cred_real, ci) || (is_search && is_within(&cred_real, target, ci)) {
            return Err(format!(
                "Blocked access to sensitive credential file '{}'.",
                target.display()
            ));
        }
    }

    for parts in SENSITIVE_REL_PATHS {
        let mut p = home.clone();
        for seg in *parts {
            p.push(seg);
        }
        let sec_real = realpath_lenient(&p);
        if is_within(target, &sec_real, ci) || (is_search && is_within(&sec_real, target, ci)) {
            return Err(format!(
                "Blocked access to sensitive credential/personal path '{}'.",
                target.display()
            ));
        }
    }

    for vault_parent in ["Documents", "Vaults"] {
        let vault_real = realpath_lenient(&home.join(vault_parent).join("Obsidian Vault"));
        let cwd_in_vault = cwd.is_some_and(|c| is_within(c, &vault_real, ci));
        if !cwd_in_vault
            && (is_within(target, &vault_real, ci)
                || (is_search && is_within(&vault_real, target, ci)))
        {
            return Err(format!(
                "Blocked direct access to Obsidian Vault '{}' from outside the vault (use field-kit-vault MCP for scoped retrieval).",
                target.display()
            ));
        }
    }

    let gh_real = realpath_lenient(&home.join(".config").join("gh"));
    if is_search && is_within(&gh_real, target, ci) {
        return Err(format!(
            "Blocked search covering sensitive GitHub CLI path '{}'.",
            target.display()
        ));
    }
    if is_within(target, &gh_real, ci) {
        let fname = target
            .file_name()
            .map(|s| s.to_string_lossy().to_lowercase())
            .unwrap_or_default();
        if is_search
            || is_same_path(target, &gh_real, ci)
            || GH_SENSITIVE_MARKERS.iter().any(|m| fname.contains(m))
        {
            return Err(format!(
                "Blocked access to sensitive GitHub CLI path '{}'.",
                target.display()
            ));
        }
    }

    let parts_cf = norm_parts(target, true);
    if parts_cf.len() >= 4
        && parts_cf[parts_cf.len() - 4..]
            == [".understory", "experiments", "model-trials", "keys.json"]
    {
        return Err(format!(
            "Blocked access to sensitive model-trials answer keys '{}'.",
            target.display()
        ));
    }

    if is_search {
        let suffixes: &[&[&str]] = &[
            &[".understory"],
            &[".understory", "experiments"],
            &[".understory", "experiments", "model-trials"],
        ];
        for suffix in suffixes {
            if parts_cf.len() >= suffix.len()
                && parts_cf[parts_cf.len() - suffix.len()..]
                    .iter()
                    .map(String::as_str)
                    .eq(suffix.iter().copied())
            {
                return Err(format!(
                    "Blocked search covering sensitive model-trials store '{}'.",
                    target.display()
                ));
            }
        }
        for rel in [
            "keys.json",
            "model-trials/keys.json",
            "experiments/model-trials/keys.json",
            ".understory/experiments/model-trials/keys.json",
        ] {
            let cand = target.join(rel);
            if cand.exists() {
                let cand_parts = norm_parts(&realpath_lenient(&cand), true);
                if cand_parts.len() >= 4
                    && cand_parts[cand_parts.len() - 4..]
                        == [".understory", "experiments", "model-trials", "keys.json"]
                {
                    return Err(format!(
                        "Blocked search rooted above sensitive model-trials answer keys '{}'.",
                        cand.display()
                    ));
                }
            }
        }
    }

    for vault_parent in ["Documents", "Vaults"] {
        let keys_real = realpath_lenient(
            &home
                .join(vault_parent)
                .join("Obsidian Vault")
                .join(".understory")
                .join("experiments")
                .join("model-trials")
                .join("keys.json"),
        );
        if is_same_path(target, &keys_real, ci) {
            return Err(format!(
                "Blocked access to sensitive model-trials answer keys '{}'.",
                target.display()
            ));
        }
        if is_search {
            let parent_match = keys_real
                .parent()
                .is_some_and(|p| is_within(target, p, ci));
            if parent_match || is_within(&keys_real, target, ci) {
                return Err(format!(
                    "Blocked search covering sensitive model-trials answer keys '{}'.",
                    target.display()
                ));
            }
        }
    }

    Ok(())
}

fn check_protected_write(target: &Path, cwd: &Path) -> Result<(), String> {
    let ci = true;
    let parts_cf = norm_parts(target, true);
    for (idx, part) in parts_cf.iter().enumerate() {
        if part == ".git" {
            if idx == parts_cf.len() - 1 {
                return Err(format!(
                    "Blocked protected write to git pointer/directory '{}'.",
                    target.display()
                ));
            }
            if idx + 1 < parts_cf.len()
                && PROTECTED_GIT_SUBPATHS.contains(&parts_cf[idx + 1].as_str())
            {
                return Err(format!(
                    "Blocked protected write to git metadata '{}'.",
                    target.display()
                ));
            }
            if idx + 3 < parts_cf.len()
                && parts_cf[idx + 1] == "worktrees"
                && PROTECTED_GIT_SUBPATHS.contains(&parts_cf[idx + 3].as_str())
            {
                return Err(format!(
                    "Blocked protected write to worktree git metadata '{}'.",
                    target.display()
                ));
            }
        }
    }

    let mut seen_dirs = HashSet::new();
    let anchors: Vec<&Path> = match target.parent() {
        Some(p) => vec![cwd, p],
        None => vec![cwd],
    };
    for anchor in anchors {
        for gd in linked_git_dirs(anchor) {
            if !seen_dirs.insert(gd.clone()) {
                continue;
            }
            if is_same_path(target, &gd, ci) {
                return Err(format!(
                    "Blocked protected write to worktree git directory '{}'.",
                    target.display()
                ));
            }
            for sub in PROTECTED_GIT_SUBPATHS {
                if is_within(target, &gd.join(sub), ci) {
                    return Err(format!(
                        "Blocked protected write to worktree git metadata '{}'.",
                        target.display()
                    ));
                }
            }
        }
    }

    let state_real = realpath_lenient(&state_dir());
    if is_within(target, &state_real, ci) {
        return Err(format!(
            "Blocked protected write to field-kit state '{}'.",
            target.display()
        ));
    }

    // Block writes to repo-local verify.cmd hooks (defense-in-depth for ADR-0040 B2).
    if parts_cf.len() >= 2
        && parts_cf[parts_cf.len() - 1] == "verify.cmd"
        && matches!(parts_cf[parts_cf.len() - 2].as_str(), ".sdd" | ".agents")
    {
        return Err(format!(
            "Blocked protected write to stop-check verification script '{}'.",
            target.display()
        ));
    }

    Ok(())
}

fn extract_scope_entry(
    entry: &serde_json::Map<String, Value>,
    cwd: &Path,
) -> Result<(String, String, PathBuf), String> {
    let plan_id = entry
        .get("plan_id")
        .and_then(|v| v.as_str())
        .filter(|s| !s.is_empty())
        .ok_or_else(|| {
            "Corrupt scope binding in active-scopes.json (missing plan_id/role).".to_string()
        })?
        .to_string();
    let role = entry
        .get("role")
        .and_then(|v| v.as_str())
        .filter(|s| !s.is_empty())
        .ok_or_else(|| {
            "Corrupt scope binding in active-scopes.json (missing plan_id/role).".to_string()
        })?
        .to_string();
    let repo_root = match entry.get("repo_root").and_then(|v| v.as_str()) {
        Some(raw) if !raw.trim().is_empty() => realpath_lenient(&expand_user_path(raw.trim())),
        _ => find_git_root(cwd),
    };
    Ok((plan_id, role, repo_root))
}

fn resolve_binding(
    data: &serde_json::Map<String, Value>,
    cwd: &Path,
) -> Result<Option<(String, String, PathBuf)>, String> {
    if let Ok(env_role) = env::var("FIELD_KIT_PLAN_ROLE") {
        let trimmed = env_role.trim();
        if !trimmed.is_empty() {
            let parts: Vec<&str> = trimmed.split('/').collect();
            if parts.len() != 2 || parts[0].is_empty() || parts[1].is_empty() {
                return Err(format!(
                    "Malformed FIELD_KIT_PLAN_ROLE '{trimmed}'; expected '<plan_id>/<role>'."
                ));
            }
            let repo_root = match env::var("FIELD_KIT_REPO_ROOT") {
                Ok(r) if !r.trim().is_empty() => realpath_lenient(&expand_user_path(r.trim())),
                _ => find_git_root(cwd),
            };
            return Ok(Some((parts[0].to_string(), parts[1].to_string(), repo_root)));
        }
    }

    let scopes_file = state_dir().join("active-scopes.json");
    if !scopes_file.exists() {
        return Ok(None);
    }
    let text = fs::read_to_string(&scopes_file)
        .map_err(|e| format!("Unreadable active-scopes.json ({e}); failing closed."))?;
    let val: Value = serde_json::from_str(&text)
        .map_err(|e| format!("Unreadable active-scopes.json ({e}); failing closed."))?;
    let scopes = val.as_object().ok_or_else(|| {
        "Invalid active-scopes.json (expected JSON object); failing closed.".to_string()
    })?;

    let now = now_secs_f64();
    let conv_id = data
        .get("conversationId")
        .or_else(|| data.get("session_id"))
        .or_else(|| data.get("sessionId"))
        .and_then(|v| v.as_str())
        .unwrap_or("")
        .trim();

    if !conv_id.is_empty() {
        if let Some(Value::Object(by_conv)) = scopes.get("by_conversation") {
            if let Some(Value::Object(entry)) = by_conv.get(conv_id) {
                let exp = entry
                    .get("expires_at")
                    .and_then(|v| v.as_f64())
                    .unwrap_or(0.0);
                if exp > now {
                    return Ok(Some(extract_scope_entry(entry, cwd)?));
                }
            }
        }
    }

    if let Some(Value::Object(by_wt)) = scopes.get("by_worktree") {
        let mut best_len: isize = -1;
        let mut best_entry: Option<&serde_json::Map<String, Value>> = None;
        let ci = is_case_insensitive_os();
        for (wt_key, val) in by_wt {
            let Some(entry) = val.as_object() else {
                continue;
            };
            let exp = entry
                .get("expires_at")
                .and_then(|v| v.as_f64())
                .unwrap_or(0.0);
            if exp <= now {
                continue;
            }
            let wt_real = realpath_lenient(Path::new(wt_key));
            let depth = wt_real.components().count() as isize;
            if is_within(cwd, &wt_real, ci) && depth > best_len {
                best_len = depth;
                best_entry = Some(entry);
            }
        }
        if let Some(entry) = best_entry {
            return Ok(Some(extract_scope_entry(entry, cwd)?));
        }
    }

    Ok(None)
}

fn check_write_scope(target: &Path, binding: &(String, String, PathBuf)) -> Result<(), String> {
    let (plan_id, role_name, repo_root) = binding;
    let plan_path = state_dir().join("plans").join(format!("{plan_id}.json"));
    let text = fs::read_to_string(&plan_path)
        .map_err(|e| format!("Bound plan '{plan_id}' could not be loaded ({e}); failing closed."))?;
    let plan: Value = serde_json::from_str(&text)
        .map_err(|e| format!("Bound plan '{plan_id}' could not be loaded ({e}); failing closed."))?;

    let roles = plan
        .get("roles")
        .and_then(|v| v.as_array())
        .ok_or_else(|| format!("Bound plan '{plan_id}' has invalid roles; failing closed."))?;

    let role = roles
        .iter()
        .find(|r| r.get("name").and_then(|v| v.as_str()) == Some(role_name.as_str()))
        .ok_or_else(|| {
            format!("Bound role '{plan_id}/{role_name}' was not found in plan '{plan_id}'.")
        })?;

    let scope_arr = role
        .get("write_scope")
        .and_then(|v| v.as_array())
        .ok_or_else(|| {
            format!("Bound role '{plan_id}/{role_name}' has invalid write_scope; failing closed.")
        })?;
    let mut scope: Vec<String> = Vec::with_capacity(scope_arr.len());
    for item in scope_arr {
        match item.as_str() {
            Some(s) => scope.push(s.to_string()),
            None => {
                return Err(format!(
                    "Bound role '{plan_id}/{role_name}' has invalid write_scope; failing closed."
                ));
            }
        }
    }
    if scope.is_empty() {
        return Err(format!(
            "Plan role '{plan_id}/{role_name}' is a read-only role (write_scope: []); edits are blocked."
        ));
    }

    let ci = is_case_insensitive_os();
    for entry in &scope {
        let p = Path::new(entry);
        if entry.starts_with('/')
            || entry.starts_with('~')
            || p.components().any(|c| matches!(c, Component::ParentDir))
        {
            return Err(format!(
                "Bound role '{plan_id}/{role_name}' has invalid write_scope entry '{entry}'."
            ));
        }
        let allowed_real = realpath_lenient(&repo_root.join(entry));
        if is_within(target, &allowed_real, ci) {
            return Ok(());
        }
    }

    Err(format!(
        "Edit to '{}' is outside write_scope {:?} for '{plan_id}/{role_name}' (repo_root: '{}').",
        target.display(),
        scope,
        repo_root.display()
    ))
}

fn evaluate(raw: &str) -> Result<(), String> {
    let (tool, args, data) = parse_payload(raw)?;
    let tool_l = tool.to_ascii_lowercase();
    let is_edit = EDIT_TOOLS.contains(&tool_l.as_str());
    let is_read = READ_TOOLS.contains(&tool_l.as_str());
    let is_search = SEARCH_TOOLS.contains(&tool_l.as_str());
    if !is_edit && !is_read && !is_search {
        return Ok(());
    }

    let cwd = resolve_cwd(&data);
    if is_search {
        for target in extract_search_targets(&args, &cwd)? {
            check_sensitive(&target, true, Some(&cwd))?;
        }
        return Ok(());
    }

    let target = extract_target_path(&args, &cwd)?;
    check_sensitive(&target, false, Some(&cwd))?;
    if is_edit {
        check_protected_write(&target, &cwd)?;
        if let Some(binding) = resolve_binding(&data, &cwd)? {
            check_write_scope(&target, &binding)?;
        }
    }
    Ok(())
}

fn emit(harness: Harness, allow: bool, reason: &str) {
    if harness == Harness::Antigravity {
        if allow {
            println!("{{\"decision\":\"ask\"}}");
        } else {
            println!("{}", json!({"decision": "deny", "reason": reason}));
        }
        return;
    }
    if allow {
        return;
    }
    println!(
        "{}",
        json!({
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason
            }
        })
    );
}

pub fn run(args: &[String], raw: &str) -> i32 {
    let harness = detect_harness(args, raw, Harness::Claude);
    match evaluate(raw) {
        Ok(()) => emit(harness, true, ""),
        Err(reason) => emit(harness, false, &reason),
    }
    0
}
