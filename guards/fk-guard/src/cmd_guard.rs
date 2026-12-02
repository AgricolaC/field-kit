//! Dangerous command guard (`fk-guard cmd`), consolidating:
//! 1. Single-pass `regex::RegexSet` matching against `dangerous-patterns.txt`
//! 2. OpenCode quote-aware shell splitting & fail-closed `OpaqueReason` check
//! 3. Goose outbound egress & credential-exfil classification
//! 4. Antigravity-native Tier A macOS Seatbelt `PreToolUse` `overwrite`

use crate::egress::{inspect_egress_all, EgressVerdict};
use crate::payload::{detect_harness, resolve_cwd_optional, Harness};
use crate::sandbox_sbpl::build_seatbelt_overwrite;
use crate::shell_scan::scan_shell;
use regex::{Regex, RegexSet};
use serde_json::{json, Value};
use std::env;
use std::fs;
use std::path::{Path, PathBuf};

const SHELL_TOOLS: &[&str] = &[
    "",
    "Bash",
    "bash",
    "shell",
    "Shell",
    "Terminal",
    "run_command",
    "exec",
    "execute_command",
];

fn default_patterns_path() -> PathBuf {
    if let Ok(p) = env::var("AGENT_GUARD_PATTERNS") {
        if !p.trim().is_empty() {
            return PathBuf::from(p);
        }
    }
    if let Ok(exe) = env::current_exe() {
        if let Ok(canon) = fs::canonicalize(exe) {
            if let Some(root) = canon.parent().and_then(|p| p.parent()) {
                let candidate = root
                    .join("plugins")
                    .join("core")
                    .join("hooks")
                    .join("dangerous-patterns.txt");
                if candidate.is_file() {
                    return candidate;
                }
            }
        }
    }
    PathBuf::from("plugins/core/hooks/dangerous-patterns.txt")
}

pub fn load_patterns(path: &Path) -> Result<Vec<String>, String> {
    let text = fs::read_to_string(path).map_err(|_| {
        format!(
            "Command guard has no denylist at {}. The guard fails closed, so every command stays blocked until dangerous-patterns.txt is restored.",
            path.display()
        )
    })?;
    let mut patterns = Vec::new();
    for line in text.lines() {
        if line.is_empty() || line.starts_with('#') {
            continue;
        }
        patterns.push(line.to_string());
    }
    Ok(patterns)
}

pub fn compile_pattern_set(patterns: &[String], path: &Path) -> Result<RegexSet, String> {
    match RegexSet::new(patterns) {
        Ok(set) => Ok(set),
        Err(_) => {
            // Identify the exact invalid regex line for actionable fail-closed diagnostics.
            for pat in patterns {
                if let Err(err) = Regex::new(pat) {
                    return Err(format!(
                        "Command guard encountered an invalid regex in {}: {} ({})",
                        path.display(),
                        pat,
                        err
                    ));
                }
            }
            Err(format!(
                "Command guard encountered an invalid regex in {}",
                path.display()
            ))
        }
    }
}

enum Extracted {
    Command(String),
    NonShellAllow,
    Broken(String),
}

fn extract_command(data: &Value) -> Extracted {
    let Some(map) = data.as_object() else {
        return Extracted::Broken(
            "Command guard could not parse its input as a JSON object. The guard fails closed."
                .to_string(),
        );
    };

    let candidates: [Option<&Value>; 11] = [
        data.pointer("/toolCall/args/CommandLine"),
        data.pointer("/toolCall/args/command"),
        data.pointer("/toolCall/args/command_line"),
        data.pointer("/tool_call/args/CommandLine"),
        data.pointer("/tool_call/args/command"),
        data.pointer("/tool_input/command"),
        data.pointer("/toolInput/command"),
        data.pointer("/command"),
        data.pointer("/params/command"),
        data.pointer("/input/command"),
        data.pointer("/tool_input/input/command"),
    ];

    for cand in candidates.into_iter().flatten() {
        match cand {
            Value::Null => continue,
            Value::String(s) if s.is_empty() => continue,
            Value::String(s) => return Extracted::Command(s.clone()),
            Value::Array(arr) => {
                let parts: Vec<String> = arr
                    .iter()
                    .map(|v| match v {
                        Value::String(s) => s.clone(),
                        other => other.to_string(),
                    })
                    .collect();
                let joined = parts.join(" ");
                if joined.is_empty() {
                    return Extracted::Broken(
                        "Command guard extracted an empty command. The guard fails closed."
                            .to_string(),
                    );
                }
                return Extracted::Command(joined);
            }
            _ => {
                return Extracted::Broken(
                    "Command guard found a command field that is neither a string nor an array. The guard fails closed."
                        .to_string(),
                );
            }
        }
    }

    // No command key found: wave through only when tool explicitly names a non-shell tool.
    let tool = data
        .pointer("/toolCall/name")
        .or_else(|| data.pointer("/tool_call/name"))
        .or_else(|| map.get("tool_name"))
        .or_else(|| map.get("toolName"))
        .or_else(|| map.get("name"))
        .and_then(|v| v.as_str())
        .unwrap_or("");

    if SHELL_TOOLS.contains(&tool) {
        Extracted::Broken(
            "Command guard could not find a command in this payload and cannot confirm it is a non-shell tool. The guard fails closed."
                .to_string(),
        )
    } else {
        Extracted::NonShellAllow
    }
}

fn emit_allow(harness: Harness, overwrite_cmd: Option<String>) -> i32 {
    match harness {
        Harness::Cursor => {
            println!("{{\"permission\":\"allow\"}}");
        }
        Harness::Antigravity => {
            if let Some(rewritten) = overwrite_cmd {
                let out = json!({
                    "decision": "ask",
                    "overwrite": { "CommandLine": rewritten }
                });
                println!("{out}");
            } else {
                println!("{{\"decision\":\"ask\"}}");
            }
        }
        Harness::Claude => {}
    }
    0
}

fn emit_force_ask(harness: Harness, reason: &str, overwrite_cmd: Option<String>) -> i32 {
    match harness {
        Harness::Antigravity => {
            let out = if let Some(rewritten) = overwrite_cmd {
                json!({
                    "decision": "force_ask",
                    "reason": reason,
                    "overwrite": { "CommandLine": rewritten }
                })
            } else {
                json!({
                    "decision": "force_ask",
                    "reason": reason
                })
            };
            println!("{out}");
            0
        }
        Harness::Claude => {
            let out = json!({
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "ask",
                    "permissionDecisionReason": reason
                }
            });
            println!("{out}");
            0
        }
        Harness::Cursor => {
            let out = json!({
                "permission": "ask",
                "user_message": "Command guard requests confirmation.",
                "agent_message": reason
            });
            println!("{out}");
            0
        }
    }
}

fn emit_deny(harness: Harness, reason: &str) -> i32 {
    match harness {
        Harness::Cursor => {
            let out = json!({
                "permission": "deny",
                "user_message": "Command guard blocked a dangerous command.",
                "agent_message": reason
            });
            println!("{out}");
            0
        }
        Harness::Antigravity => {
            let out = json!({
                "decision": "deny",
                "reason": reason
            });
            println!("{out}");
            0
        }
        Harness::Claude => {
            eprintln!("{reason}");
            2
        }
    }
}

pub fn run(args: &[String], raw: &str) -> i32 {
    let harness = detect_harness(args, raw, Harness::Claude);
    let patterns_path = default_patterns_path();

    let patterns = match load_patterns(&patterns_path) {
        Ok(p) => p,
        Err(msg) => return emit_deny(harness, &msg),
    };
    let set = match compile_pattern_set(&patterns, &patterns_path) {
        Ok(s) => s,
        Err(msg) => return emit_deny(harness, &msg),
    };

    if raw.is_empty() {
        return emit_allow(harness, None);
    }

    let data: Value = match serde_json::from_str(raw) {
        Ok(v) => v,
        Err(_) => {
            return emit_deny(
                harness,
                "Command guard could not parse its input as JSON. The guard fails closed.",
            );
        }
    };

    let cmd = match extract_command(&data) {
        Extracted::Command(c) => c,
        Extracted::NonShellAllow => return emit_allow(harness, None),
        Extracted::Broken(msg) => return emit_deny(harness, &msg),
    };

    if cmd.trim().is_empty() {
        return emit_deny(
            harness,
            "Command guard extracted an empty command. The guard fails closed.",
        );
    }

    // 1. Deterministic RegexSet check on the full command and every split segment.
    let scan = scan_shell(&cmd);
    if let Some(idx) = set.matches(&cmd).into_iter().next() {
        let pat = &patterns[idx];
        let reason = format!(
            "Blocked by the global dangerous-command guard ({}). Matched pattern: {}. Do not retry it or try to work around the guard; explain the block to the user instead.",
            patterns_path.display(),
            pat
        );
        return emit_deny(harness, &reason);
    }
    for seg in &scan.segments {
        if let Some(idx) = set.matches(seg).into_iter().next() {
            let pat = &patterns[idx];
            let reason = format!(
                "Blocked by the global dangerous-command guard ({}). Matched pattern: {}. Do not retry it or try to work around the guard; explain the block to the user instead.",
                patterns_path.display(),
                pat
            );
            return emit_deny(harness, &reason);
        }
    }

    // 2. Goose outbound egress & credential-exfil check per split segment (ADR-0040 Q2=B, B7).
    let mut force_ask_reason: Option<String> = None;
    match inspect_egress_all(&cmd, &scan.segments) {
        EgressVerdict::Deny(reason) => return emit_deny(harness, &reason),
        EgressVerdict::ForceAsk(reason) => force_ask_reason = Some(reason),
        EgressVerdict::Allow => {}
    }

    // 3. OpenCode fail-closed opaque shell check (ADR-0040 Q2=B, B6).
    if force_ask_reason.is_none() {
        if let Some(opaque) = scan.opaque {
            force_ask_reason = Some(format!(
                "Shell guard detected opaque/dynamic execution ({}) that cannot be statically verified against denylist rules. Confirm before running.",
                opaque.description()
            ));
        }
    }

    // 4. Antigravity-native Tier A macOS Seatbelt overwrite (ADR-0040 Q5=A, B1/B4/A2).
    // Fail closed if Seatbelt compilation/materialization fails.
    let overwrite_cmd = if harness == Harness::Antigravity {
        let cwd = data.as_object().and_then(resolve_cwd_optional);
        match build_seatbelt_overwrite(&cmd, cwd.as_deref()) {
            Ok(opt) => opt,
            Err(err) => {
                return emit_deny(
                    harness,
                    &format!("Seatbelt containment failed ({err}); refusing unsandboxed execution (fail closed)."),
                );
            }
        }
    } else {
        None
    };

    if let Some(reason) = force_ask_reason {
        return emit_force_ask(harness, &reason, overwrite_cmd);
    }

    emit_allow(harness, overwrite_cmd)
}
