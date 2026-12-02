// ---------------------------------------------------------------
// VENDORED: adapted from upstream; re-derive rather than patching blindly.
//   Source:    https://github.com/block/goose
//   Path:      crates/goose/src/tool_monitor.rs
//   Commit:    8c075f52d5142f95a274ff8e737705682dd3a7dc  (2026-12-01)
//   Author:    Block / Goose contributors
//   License:   Apache-2.0
//   Adapted:   guards/fk-guard/src/tool_monitor.rs: persisted per-conversation consecutive identical tool-call repetition breaker (REP-001) with stale-file GC
//   Deviation: 145 lines: replaced async_trait/rmcp in-memory struct with flock-persisted atomic JSON state per conversationId and stale state GC
// ---------------------------------------------------------------

//! Consecutive identical tool-call doom-loop breaker (`fk-guard tool-monitor`).

use crate::payload::{detect_harness, state_dir, write_atomic, Harness};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::env;
use std::fs::{self, OpenOptions};
use std::os::unix::io::AsRawFd;
use std::path::Path;
use std::time::{SystemTime, UNIX_EPOCH};

const DEFAULT_MAX_REPETITIONS: u32 = 3;
const STALE_SECS: u64 = 3600;

#[derive(Debug, Default, Serialize, Deserialize)]
struct MonitorState {
    last_hash: String,
    last_tool: String,
    repeat_count: u32,
    updated_at: u64,
}

fn now_secs() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
}

fn max_repetitions() -> u32 {
    env::var("FK_GUARD_MAX_REPEATS")
        .ok()
        .and_then(|v| v.parse::<u32>().ok())
        .filter(|&n| n >= 2)
        .unwrap_or(DEFAULT_MAX_REPETITIONS)
}

fn canonical_json(val: &Value) -> String {
    match val {
        Value::Object(map) => {
            let mut keys: Vec<&String> = map.keys().collect();
            keys.sort();
            let mut out = String::from("{");
            for (i, k) in keys.iter().enumerate() {
                if i > 0 {
                    out.push(',');
                }
                out.push_str(&serde_json::to_string(k).unwrap_or_default());
                out.push(':');
                out.push_str(&canonical_json(&map[*k]));
            }
            out.push('}');
            out
        }
        Value::Array(arr) => {
            let mut out = String::from("[");
            for (i, v) in arr.iter().enumerate() {
                if i > 0 {
                    out.push(',');
                }
                out.push_str(&canonical_json(v));
            }
            out.push(']');
            out
        }
        other => serde_json::to_string(other).unwrap_or_default(),
    }
}

fn call_fingerprint(tool: &str, args: &Value) -> String {
    let mut hasher = Sha256::new();
    hasher.update(tool.as_bytes());
    hasher.update(b"\0");
    hasher.update(canonical_json(args).as_bytes());
    format!("{:x}", hasher.finalize())
}

fn safe_conv_filename(conv_id: &str) -> String {
    let mut hasher = Sha256::new();
    hasher.update(conv_id.as_bytes());
    let h = format!("{:x}", hasher.finalize());
    format!("{}.json", &h[..16])
}

/// Opportunistically prune stale monitor state files older than `STALE_SECS` (A5).
fn gc_stale_files(dir: &Path, now: u64, keep_name: &str) {
    let Ok(entries) = fs::read_dir(dir) else {
        return;
    };
    for entry in entries.flatten().take(32) {
        let fname = entry.file_name();
        if fname.to_string_lossy() == keep_name {
            continue;
        }
        let Ok(meta) = entry.metadata() else {
            continue;
        };
        let Ok(mtime) = meta.modified() else {
            continue;
        };
        let age = mtime
            .duration_since(UNIX_EPOCH)
            .map(|d| now.saturating_sub(d.as_secs()))
            .unwrap_or(0);
        if age > STALE_SECS {
            let _ = fs::remove_file(entry.path());
        }
    }
}

/// Record one call and return `Some(repeat_count)` if `repeat_count >= limit`.
pub fn check_and_record(conv_id: &str, tool: &str, args: &Value, limit: u32) -> Option<u32> {
    if conv_id.is_empty() || tool.is_empty() {
        return None;
    }
    let dir = state_dir().join("tool-monitor");
    fs::create_dir_all(&dir).ok()?;
    let fname = safe_conv_filename(conv_id);
    let path = dir.join(&fname);
    let lock_path = path.with_extension("lock");

    let lock_file = OpenOptions::new()
        .create(true)
        .write(true)
        .truncate(false)
        .open(&lock_path)
        .ok()?;
    unsafe {
        libc::flock(lock_file.as_raw_fd(), libc::LOCK_EX);
    }

    let now = now_secs();
    let mut state: MonitorState = fs::read_to_string(&path)
        .ok()
        .and_then(|s| serde_json::from_str(&s).ok())
        .unwrap_or_default();

    if state.updated_at > 0 && now.saturating_sub(state.updated_at) > STALE_SECS {
        state = MonitorState::default();
    }

    let fp = call_fingerprint(tool, args);
    if state.last_hash == fp {
        state.repeat_count = state.repeat_count.saturating_add(1);
    } else {
        state.last_hash = fp;
        state.last_tool = tool.to_string();
        state.repeat_count = 1;
    }
    state.updated_at = now;

    if let Ok(serialized) = serde_json::to_string(&state) {
        let _ = write_atomic(&path, serialized.as_bytes());
    }
    gc_stale_files(&dir, now, &fname);

    unsafe {
        libc::flock(lock_file.as_raw_fd(), libc::LOCK_UN);
    }

    if state.repeat_count >= limit {
        Some(state.repeat_count)
    } else {
        None
    }
}

pub fn run(args: &[String], raw: &str) -> i32 {
    let harness = detect_harness(args, raw, Harness::Antigravity);
    let data: Value = match serde_json::from_str(raw) {
        Ok(v) => v,
        Err(_) => {
            if harness == Harness::Antigravity {
                println!("{{\"decision\":\"ask\"}}");
            }
            return 0;
        }
    };

    let conv_id = data
        .get("conversationId")
        .or_else(|| data.get("conversation_id"))
        .or_else(|| data.get("session_id"))
        .or_else(|| data.get("sessionId"))
        .and_then(|v| v.as_str())
        .unwrap_or("");

    let (tool_name, tool_args) =
        if let Some(call) = data.get("toolCall").or_else(|| data.get("tool_call")) {
            (
                call.get("name").and_then(|v| v.as_str()).unwrap_or(""),
                call.get("args").cloned().unwrap_or(Value::Null),
            )
        } else {
            (
                data.get("tool_name")
                    .or_else(|| data.get("toolName"))
                    .or_else(|| data.get("name"))
                    .and_then(|v| v.as_str())
                    .unwrap_or(""),
                data.get("tool_input")
                    .or_else(|| data.get("toolInput"))
                    .or_else(|| data.get("input"))
                    .cloned()
                    .unwrap_or(Value::Null),
            )
        };

    let limit = max_repetitions();
    if let Some(count) = check_and_record(conv_id, tool_name, &tool_args, limit) {
        let reason = format!(
            "[REP-001] Tool '{tool_name}' has been called with identical arguments {count} times in a row (limit {limit}). Stop retrying the same action and change approach or confirm with the user."
        );
        match harness {
            Harness::Antigravity => {
                println!("{}", json!({"decision": "force_ask", "reason": reason}));
            }
            Harness::Claude => {
                println!(
                    "{}",
                    json!({
                        "hookSpecificOutput": {
                            "hookEventName": "PreToolUse",
                            "permissionDecision": "ask",
                            "permissionDecisionReason": reason
                        }
                    })
                );
            }
            Harness::Cursor => {
                println!(
                    "{}",
                    json!({"permission": "ask", "user_message": "Doom-loop detected", "agent_message": reason})
                );
            }
        }
        return 0;
    }

    if harness == Harness::Antigravity {
        println!("{{\"decision\":\"ask\"}}");
    }
    0
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn canonical_json_is_key_order_independent() {
        let a = json!({"b": 1, "a": {"y": 2, "x": 3}});
        let b = json!({"a": {"x": 3, "y": 2}, "b": 1});
        assert_eq!(canonical_json(&a), canonical_json(&b));
    }
}
