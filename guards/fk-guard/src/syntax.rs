//! PostToolUse fail-open syntax feedback hook (`fk-guard syntax`).
//!
//! In-process JSON (`serde_json`) and TOML (`toml`) validation with zero
//! subprocess startup, plus fast `python3 -m py_compile` / `bash -n` / `sh -n`
//! dispatch for Python and shell files.

use crate::payload::{detect_harness, expand_user_path, realpath_lenient, Harness};
use serde_json::{json, Value};
use std::fs;
use std::io::Read;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::thread;
use std::time::{Duration, Instant};

const MAX_BYTES: u64 = 2 * 1024 * 1024;
const SUBPROCESS_TIMEOUT: Duration = Duration::from_secs(3);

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

const PATH_KEYS: &[&str] = &[
    "file_path",
    "notebook_path",
    "targetfile",
    "target_file",
    "path",
    "absolute_path",
    "absolutepath",
];

fn unquote_path(val: &Value) -> Option<String> {
    let mut s = val.as_str()?.to_string();
    if s.len() >= 2 && s.starts_with('"') && s.ends_with('"') {
        if let Ok(Value::String(inner)) = serde_json::from_str::<Value>(&s) {
            s = inner;
        }
    }
    let trimmed = s.trim();
    if trimmed.is_empty() || trimmed.contains('\0') {
        return None;
    }
    Some(trimmed.to_string())
}

fn extract_edit_path(data: &serde_json::Map<String, Value>) -> Option<PathBuf> {
    let (name, args) = if let Some(Value::Object(call)) =
        data.get("toolCall").or_else(|| data.get("tool_call"))
    {
        (
            call.get("name")
                .and_then(|v| v.as_str())
                .unwrap_or("")
                .trim()
                .to_ascii_lowercase(),
            call.get("args")?,
        )
    } else {
        let name = data
            .get("tool_name")
            .or_else(|| data.get("toolName"))
            .or_else(|| data.get("name"))
            .and_then(|v| v.as_str())
            .unwrap_or("")
            .trim()
            .to_ascii_lowercase();
        let args = data
            .get("tool_input")
            .or_else(|| data.get("toolInput"))
            .or_else(|| data.get("input"))?;
        (name, args)
    };

    if !EDIT_TOOLS.contains(&name.as_str()) {
        return None;
    }
    let args_map = args.as_object()?;
    let mut raw_path = None;
    for key in PATH_KEYS {
        for (k, v) in args_map {
            if k.to_ascii_lowercase() == *key && !v.is_null() {
                if let Some(p) = unquote_path(v) {
                    raw_path = Some(p);
                    break;
                }
            }
        }
        if raw_path.is_some() {
            break;
        }
    }
    let raw = raw_path?;
    let cwd = data
        .get("cwd")
        .and_then(|v| v.as_str())
        .filter(|s| !s.trim().is_empty())
        .map(|s| expand_user_path(s.trim()))
        .unwrap_or_else(|| std::env::current_dir().unwrap_or_else(|_| PathBuf::from("/")));
    let cand = expand_user_path(&raw);
    let full = if cand.is_absolute() {
        cand
    } else {
        cwd.join(cand)
    };
    Some(realpath_lenient(&full))
}

enum Kind {
    Python,
    Json,
    Toml,
    Bash,
    Sh,
}

fn detect_kind(path: &Path) -> Option<Kind> {
    if let Some(ext) = path.extension().and_then(|e| e.to_str()) {
        return match ext.to_ascii_lowercase().as_str() {
            "py" => Some(Kind::Python),
            "json" => Some(Kind::Json),
            "toml" => Some(Kind::Toml),
            "sh" | "bash" => Some(Kind::Bash),
            _ => None,
        };
    }
    let mut file = fs::File::open(path).ok()?;
    let mut buf = [0u8; 160];
    let n = file.read(&mut buf).ok()?;
    let first = String::from_utf8_lossy(&buf[..n]);
    let line = first.lines().next()?.trim();
    if !line.starts_with("#!") {
        return None;
    }
    if line.contains("python") {
        Some(Kind::Python)
    } else if line.contains("bash") {
        Some(Kind::Bash)
    } else if line.ends_with("/sh") || line.contains(" sh") {
        Some(Kind::Sh)
    } else {
        None
    }
}

fn run_with_timeout(mut cmd: Command, timeout: Duration) -> Option<(bool, String)> {
    let mut child = cmd
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::piped())
        .spawn()
        .ok()?;
    let err_pipe = child.stderr.take();
    let err_thread = thread::spawn(move || {
        let mut s = String::new();
        if let Some(mut p) = err_pipe {
            let _ = p.read_to_string(&mut s);
        }
        s
    });
    let deadline = Instant::now() + timeout;
    let status = loop {
        match child.try_wait() {
            Ok(Some(st)) => break st,
            Ok(None) => {
                if Instant::now() >= deadline {
                    let _ = child.kill();
                    let _ = child.wait();
                    let _ = err_thread.join();
                    return None;
                }
                thread::sleep(Duration::from_millis(15));
            }
            Err(_) => {
                let _ = child.kill();
                let _ = err_thread.join();
                return None;
            }
        }
    };
    let stderr = err_thread.join().unwrap_or_default();
    Some((status.success(), stderr))
}

pub fn check_file(path: &Path) -> Option<String> {
    let meta = fs::metadata(path).ok()?;
    if !meta.is_file() || meta.len() > MAX_BYTES {
        return None;
    }
    let kind = detect_kind(path)?;
    let fname = path
        .file_name()
        .map(|s| s.to_string_lossy().into_owned())
        .unwrap_or_else(|| path.display().to_string());

    match kind {
        Kind::Json => {
            let text = fs::read_to_string(path).ok()?;
            match serde_json::from_str::<Value>(&text) {
                Ok(_) => None,
                Err(e) => Some(format!(
                    "JSON syntax error in {fname}:{}:{}: {e}",
                    e.line(),
                    e.column()
                )),
            }
        }
        Kind::Toml => {
            let text = fs::read_to_string(path).ok()?;
            match text.parse::<toml::Table>() {
                Ok(_) => None,
                Err(e) => Some(format!("TOML syntax error in {fname}: {e}")),
            }
        }
        Kind::Python => {
            let mut cmd = Command::new("python3");
            cmd.args([
                "-S",
                "-c",
                "import sys\ntry:\n compile(open(sys.argv[1], encoding='utf-8').read(), sys.argv[1], 'exec')\nexcept SyntaxError as e:\n loc = f':{e.lineno}' if e.lineno else ''\n sys.stderr.write(f'{loc}: {e.msg}\\n')\n sys.exit(1)\n",
            ])
            .arg(path);
            let (ok, err) = run_with_timeout(cmd, SUBPROCESS_TIMEOUT)?;
            if ok {
                None
            } else {
                let detail = err
                    .lines()
                    .find(|l| !l.trim().is_empty())
                    .unwrap_or(": syntax error")
                    .trim();
                Some(format!("Python syntax error in {fname}{detail}"))
            }
        }
        Kind::Bash | Kind::Sh => {
            let shell = match kind {
                Kind::Bash => "bash",
                _ => "sh",
            };
            let mut cmd = Command::new(shell);
            cmd.arg("-n").arg(path);
            let (ok, err) = run_with_timeout(cmd, SUBPROCESS_TIMEOUT)?;
            if ok {
                None
            } else {
                let lines: Vec<&str> = err.lines().take(3).collect();
                let summary = if lines.is_empty() {
                    format!("{shell} -n failed")
                } else {
                    lines.join(" | ")
                };
                Some(format!("Shell syntax error in {fname}: {summary}"))
            }
        }
    }
}

pub fn run(args: &[String], raw: &str) -> i32 {
    let harness = detect_harness(args, raw, Harness::Claude);
    let mut diagnostic: Option<String> = None;

    if !raw.trim().is_empty() {
        if let Ok(Value::Object(map)) = serde_json::from_str::<Value>(raw) {
            let has_err = map
                .get("error")
                .map(|v| match v {
                    Value::Null => false,
                    Value::Bool(b) => *b,
                    Value::String(s) => !s.is_empty(),
                    _ => true,
                })
                .unwrap_or(false);
            if !has_err {
                if let Some(target) = extract_edit_path(&map) {
                    diagnostic = check_file(&target);
                }
            }
        }
    }

    match harness {
        Harness::Antigravity => {
            if let Some(msg) = diagnostic {
                eprintln!("syntax-check: {msg}");
            }
            println!("{{}}");
        }
        Harness::Claude | Harness::Cursor => {
            if let Some(msg) = diagnostic {
                let out = json!({
                    "hookSpecificOutput": {
                        "hookEventName": "PostToolUse",
                        "additionalContext": format!("Post-edit syntax check failed: {msg}. Fix the syntax error before proceeding.")
                    }
                });
                println!("{out}");
            }
        }
    }
    0
}
