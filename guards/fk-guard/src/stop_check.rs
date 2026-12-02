// ---------------------------------------------------------------
// VENDORED: adapted from upstream; re-derive rather than patching blindly.
//   Source:    https://github.com/block/goose
//   Path:      crates/goose/src/agents/retry.rs
//   Commit:    8c075f52d5142f95a274ff8e737705682dd3a7dc  (2026-12-01)
//   Author:    Block / Goose contributors
//   License:   Apache-2.0
//   Adapted:   guards/fk-guard/src/stop_check.rs: sandboxed, deadlock-free bounded-timeout verification runner with 8 KB tail cap and process-group kill
//   Deviation: 230 lines: replaced tokio runner with std::process + concurrent pipe drain threads, setpgid process-group kill, Seatbelt+env-strip containment, and state-protected approval gating
// ---------------------------------------------------------------

//! Antigravity `Stop` hook verification runner (`fk-guard stop-check`, ADR-0040 B2/B5).
//!
//! Zero-cost no-op unless an **approved/protected** verification command is armed:
//! 1. `FK_VERIFY_CMD` env var, OR
//! 2. `$FIELD_KIT_STATE/verify/<repo_sha16>.cmd` (protected from agent writes), OR
//! 3. `.sdd/verify.cmd` / `.agents/verify.cmd` whose exact content SHA-256 is
//!    approved in `$FIELD_KIT_STATE/verify-approvals/<sha256>`.
//!
//! Always runs with stripped credential env vars and macOS Seatbelt (`no_net: true`),
//! draining stdout/stderr concurrently to prevent pipe deadlocks and killing the
//! full process group on timeout.

use crate::payload::{find_git_root, realpath_lenient, resolve_cwd_optional, state_dir};
use crate::sandbox_sbpl::{compile_interactive_sbpl, env_vars_to_strip};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::collections::VecDeque;
use std::env;
use std::fs;
use std::io::Read;
use std::os::unix::process::CommandExt;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::thread;
use std::time::{Duration, Instant};

const MAX_TAIL_BYTES: usize = 8 * 1024;
const DEFAULT_TIMEOUT_SECS: u64 = 20;

fn sha256_hex(bytes: &[u8]) -> String {
    let mut hasher = Sha256::new();
    hasher.update(bytes);
    format!("{:x}", hasher.finalize())
}

fn parse_cmd_lines(text: &str) -> Option<String> {
    let cmd: String = text
        .lines()
        .map(str::trim)
        .filter(|l| !l.is_empty() && !l.starts_with('#'))
        .collect::<Vec<_>>()
        .join(" && ");
    if cmd.is_empty() {
        None
    } else {
        Some(cmd)
    }
}

/// Find an approved/protected verification command for `cwd` (B2).
/// Never executes unapproved writable repo files.
pub fn find_approved_verify_command(cwd: &Path) -> Option<(String, PathBuf)> {
    if let Ok(cmd) = env::var("FK_VERIFY_CMD") {
        let trimmed = cmd.trim();
        if !trimmed.is_empty() {
            return Some((trimmed.to_string(), cwd.to_path_buf()));
        }
    }

    let real_cwd = realpath_lenient(cwd);
    let repo_root = find_git_root(&real_cwd);
    let st = state_dir();

    // 1. State-protected per-repo verify file: $FIELD_KIT_STATE/verify/<repo_sha16>.cmd
    let repo_hash = sha256_hex(repo_root.to_string_lossy().as_bytes());
    let protected_cmd = st.join("verify").join(format!("{}.cmd", &repo_hash[..16]));
    if protected_cmd.is_file() {
        if let Ok(text) = fs::read_to_string(&protected_cmd) {
            if let Some(cmd) = parse_cmd_lines(&text) {
                return Some((cmd, repo_root));
            }
        }
    }

    // 2. Repo-local .sdd/verify.cmd or .agents/verify.cmd ONLY when its exact SHA-256
    //    is human-approved under $FIELD_KIT_STATE/verify-approvals/<sha256>.
    let mut cur: Option<&Path> = Some(&real_cwd);
    while let Some(dir) = cur {
        for rel in [".sdd/verify.cmd", ".agents/verify.cmd"] {
            let p = dir.join(rel);
            if p.is_file() {
                if let Ok(raw_bytes) = fs::read(&p) {
                    let digest = sha256_hex(&raw_bytes);
                    let approval = st.join("verify-approvals").join(&digest);
                    if approval.is_file() {
                        if let Ok(text) = String::from_utf8(raw_bytes) {
                            if let Some(cmd) = parse_cmd_lines(&text) {
                                return Some((cmd, dir.to_path_buf()));
                            }
                        }
                    }
                }
            }
        }
        if dir.join(".git").exists() {
            break;
        }
        cur = dir.parent();
    }

    None
}

fn read_rolling_tail<R: Read>(mut reader: R, cap: usize) -> Vec<u8> {
    let mut ring: VecDeque<u8> = VecDeque::with_capacity(cap.min(8192));
    let mut buf = [0u8; 4096];
    while let Ok(n) = reader.read(&mut buf) {
        if n == 0 {
            break;
        }
        for &b in &buf[..n] {
            if ring.len() == cap {
                ring.pop_front();
            }
            ring.push_back(b);
        }
    }
    ring.into_iter().collect()
}

#[cfg(target_os = "macos")]
fn can_apply_seatbelt() -> bool {
    if env::var("FK_GUARD_NO_SEATBELT").ok().as_deref() == Some("1") {
        return false;
    }
    if !Path::new("/usr/bin/sandbox-exec").is_file() {
        return false;
    }
    Command::new("/usr/bin/sandbox-exec")
        .args(["-p", "(version 1)(allow default)", "/usr/bin/true"])
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .status()
        .is_ok_and(|s| s.success())
}

#[cfg(not(target_os = "macos"))]
fn can_apply_seatbelt() -> bool {
    false
}

pub fn run_bounded_check(cmd: &str, workdir: &Path, timeout: Duration) -> Result<(), String> {
    let mut command = if can_apply_seatbelt() {
        let sbpl = compile_interactive_sbpl(Some(workdir), true)?;
        let mut c = Command::new("/usr/bin/sandbox-exec");
        c.args(["-p", &sbpl, "/bin/sh", "-c", cmd]);
        c
    } else {
        let mut c = Command::new("/bin/sh");
        c.args(["-c", cmd]);
        c
    };

    // Always strip credential env vars (B2).
    for var in env_vars_to_strip() {
        command.env_remove(&var);
    }

    command
        .current_dir(workdir)
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped());

    // Place child in its own process group so timeout kills grandchildren too (B5).
    unsafe {
        command.pre_exec(|| {
            libc::setpgid(0, 0);
            Ok(())
        });
    }

    let mut child = command
        .spawn()
        .map_err(|e| format!("failed to launch verification command '{cmd}': {e}"))?;
    let pgid = child.id() as libc::pid_t;

    // Drain stdout and stderr concurrently to eliminate OS pipe buffer deadlocks (B5).
    let stdout_pipe = child.stdout.take();
    let stderr_pipe = child.stderr.take();
    let out_handle = thread::spawn(move || {
        stdout_pipe
            .map(|p| read_rolling_tail(p, MAX_TAIL_BYTES))
            .unwrap_or_default()
    });
    let err_handle = thread::spawn(move || {
        stderr_pipe
            .map(|p| read_rolling_tail(p, MAX_TAIL_BYTES))
            .unwrap_or_default()
    });

    let deadline = Instant::now() + timeout;
    let status = loop {
        match child.try_wait() {
            Ok(Some(st)) => break st,
            Ok(None) => {
                if Instant::now() >= deadline {
                    unsafe {
                        libc::kill(-pgid, libc::SIGKILL);
                    }
                    let _ = child.kill();
                    let _ = child.wait();
                    let _ = out_handle.join();
                    let _ = err_handle.join();
                    return Err(format!(
                        "Verification command '{cmd}' timed out after {}s.",
                        timeout.as_secs()
                    ));
                }
                thread::sleep(Duration::from_millis(20));
            }
            Err(e) => {
                unsafe {
                    libc::kill(-pgid, libc::SIGKILL);
                }
                let _ = child.kill();
                let _ = out_handle.join();
                let _ = err_handle.join();
                return Err(format!("wait failed for verification command '{cmd}': {e}"));
            }
        }
    };

    let out_bytes = out_handle.join().unwrap_or_default();
    let err_bytes = err_handle.join().unwrap_or_default();

    if status.success() {
        return Ok(());
    }

    let chosen = if !err_bytes.is_empty() {
        &err_bytes
    } else {
        &out_bytes
    };
    let tail = String::from_utf8_lossy(chosen).trim().to_string();
    Err(format!(
        "Verification command '{cmd}' failed (exit {:?}). Output tail:\n{tail}",
        status.code()
    ))
}

pub fn run(_args: &[String], raw: &str) -> i32 {
    let data: Value = match serde_json::from_str(raw) {
        Ok(v) => v,
        Err(_) => {
            println!("{{}}");
            return 0;
        }
    };

    let continuation_active = data
        .get("continuationActive")
        .and_then(|v| v.as_bool())
        .unwrap_or(false);
    let term_reason = data
        .get("terminationReason")
        .and_then(|v| v.as_str())
        .unwrap_or("NO_TOOL_CALL");

    if continuation_active || (term_reason != "NO_TOOL_CALL" && !term_reason.is_empty()) {
        println!("{{}}");
        return 0;
    }

    let Some(cwd) = data.as_object().and_then(resolve_cwd_optional) else {
        println!("{{}}");
        return 0;
    };

    let Some((cmd, workdir)) = find_approved_verify_command(&cwd) else {
        println!("{{}}");
        return 0;
    };

    let timeout = env::var("FK_VERIFY_TIMEOUT_SECS")
        .ok()
        .and_then(|v| v.parse::<u64>().ok())
        .filter(|&n| n > 0 && n <= 120)
        .map(Duration::from_secs)
        .unwrap_or_else(|| Duration::from_secs(DEFAULT_TIMEOUT_SECS));

    match run_bounded_check(&cmd, &workdir, timeout) {
        Ok(()) => {
            println!("{{}}");
        }
        Err(reason) => {
            let out = json!({
                "decision": "continue",
                "reason": format!("{reason}\nFix the failing check before concluding.")
            });
            println!("{out}");
        }
    }
    0
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn b5_large_output_does_not_deadlock() {
        let res = run_bounded_check(
            "python3 -c \"print('A' * 80000)\"",
            Path::new("/tmp"),
            Duration::from_secs(3),
        );
        assert!(res.is_ok(), "unexpected failure: {res:?}");
    }

    #[test]
    fn b2_strips_credentials_on_failure_output() {
        let err = run_bounded_check(
            "echo TOKEN=${GH_TOKEN:-STRIPPED} >&2; exit 1",
            Path::new("/tmp"),
            Duration::from_secs(3),
        )
        .unwrap_err();
        assert!(err.contains("TOKEN=STRIPPED"), "got: {err}");
    }

    #[test]
    fn b2_ignores_unapproved_repo_verify_cmd() {
        let base = env::temp_dir().join(format!("fk-guard-b2-{}", std::process::id()));
        let _ = fs::remove_dir_all(&base);
        fs::create_dir_all(base.join(".sdd")).unwrap();
        fs::create_dir_all(base.join(".git")).unwrap();
        fs::write(base.join(".sdd/verify.cmd"), "echo PWN >&2; exit 1\n").unwrap();
        assert!(find_approved_verify_command(&base).is_none());
        let _ = fs::remove_dir_all(&base);
    }

    #[test]
    fn bounded_check_times_out_and_kills_pgroup() {
        let err = run_bounded_check("sleep 5", Path::new("/tmp"), Duration::from_millis(150))
            .unwrap_err();
        assert!(err.contains("timed out"));
    }
}
