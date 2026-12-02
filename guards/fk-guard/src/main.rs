//! `fk-guard` — Unified compiled Rust hook binary for field-kit (ADR-0040).
//!
//! Subcommands:
//!   fk-guard cmd [claude|antigravity|cursor]
//!   fk-guard file-ops [claude|antigravity]
//!   fk-guard subagent [claude|antigravity] [pre|post]
//!   fk-guard syntax [claude|antigravity]
//!   fk-guard tool-monitor [claude|antigravity]
//!   fk-guard stop-check
//!   fk-guard session-start
//!   fk-guard doctor

mod cmd_guard;
mod egress;
mod file_ops;
mod payload;
mod sandbox_sbpl;
mod shell_scan;
mod stop_check;
mod subagent;
mod syntax;
mod tool_monitor;

use serde_json::json;
use std::env;
use std::io::{self, Read};
use std::path::PathBuf;
use std::process;

fn read_stdin() -> String {
    let mut buf = String::new();
    let _ = io::stdin().read_to_string(&mut buf);
    buf
}

fn run_session_start(raw: &str) -> i32 {
    let data: serde_json::Value = serde_json::from_str(raw).unwrap_or(serde_json::Value::Null);
    let has_verify = data
        .as_object()
        .and_then(payload::resolve_cwd_optional)
        .is_some_and(|cwd| stop_check::find_approved_verify_command(&cwd).is_some());
    let seatbelt = cfg!(target_os = "macos")
        && env::var("FK_GUARD_NO_SEATBELT").ok().as_deref() != Some("1")
        && std::path::Path::new("/usr/bin/sandbox-exec").is_file();
    let status_md = format!(
        "**field-kit `fk-guard`** active · Seatbelt `overwrite`: `{}` · `stop-check`: `{}` · `REP-001` doom-loop: `N=3`",
        if seatbelt { "on" } else { "off" },
        if has_verify { "armed" } else { "idle" }
    );
    let out = json!({
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": "",
                    "metadata": {
                        "user_markdown": status_md
                    }
                }
            }
        ]
    });
    println!("{out}");
    0
}

fn run_doctor() -> i32 {
    let pat_path = env::var("AGENT_GUARD_PATTERNS")
        .map(PathBuf::from)
        .unwrap_or_else(|_| {
            env::current_exe()
                .ok()
                .and_then(|p| std::fs::canonicalize(p).ok())
                .and_then(|p| p.parent().and_then(|d| d.parent()).map(|r| r.join("plugins/core/hooks/dangerous-patterns.txt")))
                .unwrap_or_else(|| PathBuf::from("plugins/core/hooks/dangerous-patterns.txt"))
        });

    let patterns = match cmd_guard::load_patterns(&pat_path) {
        Ok(p) => p,
        Err(e) => {
            eprintln!("fk-guard doctor: FAIL: {e}");
            return 1;
        }
    };
    if let Err(e) = cmd_guard::compile_pattern_set(&patterns, &pat_path) {
        eprintln!("fk-guard doctor: FAIL: {e}");
        return 1;
    }
    let sbpl_ok = sandbox_sbpl::compile_interactive_sbpl(Some(std::path::Path::new("/tmp")), false).is_ok();
    let sandbox_bin = std::path::Path::new("/usr/bin/sandbox-exec").is_file();
    println!(
        "fk-guard doctor: OK ({} patterns compiled from {}, sbpl={}, sandbox-exec={})",
        patterns.len(),
        pat_path.display(),
        if sbpl_ok { "ok" } else { "err" },
        if sandbox_bin { "present" } else { "absent" }
    );
    0
}

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    let Some(subcmd) = args.first().map(String::as_str) else {
        eprintln!("Usage: fk-guard <cmd|file-ops|subagent|syntax|tool-monitor|stop-check|session-start|doctor> [args...]");
        process::exit(2);
    };
    let rest = &args[1..];
    let code = match subcmd {
        "doctor" => run_doctor(),
        "cmd" => cmd_guard::run(rest, &read_stdin()),
        "file-ops" => file_ops::run(rest, &read_stdin()),
        "subagent" => subagent::run(rest, &read_stdin()),
        "syntax" => syntax::run(rest, &read_stdin()),
        "tool-monitor" => tool_monitor::run(rest, &read_stdin()),
        "stop-check" => stop_check::run(rest, &read_stdin()),
        "session-start" => run_session_start(&read_stdin()),
        other => {
            eprintln!("fk-guard: unknown subcommand '{other}'");
            2
        }
    };
    process::exit(code);
}
