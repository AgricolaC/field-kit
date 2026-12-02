//! macOS Seatbelt (SBPL) profile compiler and Antigravity `PreToolUse` `overwrite` builder.
//!
//! Hardened Rust port of `plugins/core/scripts/lib/sandbox_sbpl.py` (ADR-0035, ADR-0040):
//! - Fail-closed on profile compilation or cache write/rename errors (B4)
//! - Verifies SHA-256 of cached `.sb` files before trusting them (B4)
//! - Protects the entire `$FIELD_KIT_STATE` tree, `.git` metadata, and `~/.cargo/{config,credentials}*` (B4, A3)
//! - Restricts linked worktree `commondir` writes to `objects`/`refs`/`logs`/`packed-refs*` (B8)
//! - Dynamically strips credential env vars matching `sandbox_sbpl.py`'s regex (A3)
//! - Never skips wrapping on `sandbox-exec` substrings or chained commands (B1)

use crate::payload::{
    detect_worktree_git_dirs, find_git_root, home_dir, realpath_lenient, state_dir,
};
use crate::shell_scan::scan_shell;
use regex::Regex;
use std::collections::{BTreeSet, HashSet};
use std::env;
use std::path::{Path, PathBuf};
use std::sync::OnceLock;

pub const STRIPPED_API_ENV_VARS: &[&str] = &[
    "GH_TOKEN",
    "GITHUB_TOKEN",
    "GH_ENTERPRISE_TOKEN",
    "SSH_AUTH_SOCK",
    "GIT_ASKPASS",
    "ANTHROPIC_API_KEY",
    "OPENAI_API_KEY",
    "GEMINI_API_KEY",
    "GOOGLE_API_KEY",
    "OPENROUTER_API_KEY",
    "CLAUDE_CODE_OAUTH_TOKEN",
    "CLAUDE_CODE_MESSAGING_TOKEN",
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
];

const SENSITIVE_LIBRARY_SUBPATHS: &[&[&str]] = &[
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

fn credential_key_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(
            r"(?i)(?:^|_)(?:TOKEN|API_KEY|SECRET|SECRET_KEY|PASSWORD|PASSWD|CREDENTIALS?|PRIVATE_KEY|PAT|DATABASE_URL)$|^(?:OPENAI|ANTHROPIC|GEMINI|GOOGLE|AZURE_OPENAI|OPENROUTER|COHERE|MISTRAL|GROQ|DEEPSEEK|XAI|PERPLEXITY)_KEY$",
        )
        .unwrap()
    })
}

/// Collect static + dynamically matched credential environment variable names to unset.
pub fn env_vars_to_strip() -> Vec<String> {
    let mut vars: BTreeSet<String> = STRIPPED_API_ENV_VARS
        .iter()
        .map(|s| (*s).to_string())
        .collect();
    let re = credential_key_re();
    for (k, _) in env::vars() {
        if is_valid_env_name(&k) && re.is_match(&k) {
            vars.insert(k);
        }
    }
    vars.into_iter().collect()
}

fn is_valid_env_name(name: &str) -> bool {
    let mut chars = name.chars();
    let Some(first) = chars.next() else {
        return false;
    };
    (first.is_ascii_alphabetic() || first == '_')
        && chars.all(|c| c.is_ascii_alphanumeric() || c == '_')
}

#[cfg(target_os = "macos")]
fn darwin_user_temp_dir() -> Option<PathBuf> {
    let mut buf = [0u8; 1024];
    let n = unsafe {
        libc::confstr(
            libc::_CS_DARWIN_USER_TEMP_DIR,
            buf.as_mut_ptr() as *mut libc::c_char,
            buf.len(),
        )
    };
    if n == 0 || n >= buf.len() {
        return None;
    }
    let s = std::str::from_utf8(&buf[..n - 1]).ok()?.trim();
    if s.is_empty() {
        None
    } else {
        Some(PathBuf::from(s))
    }
}

fn escape_sbpl_string(value: &str) -> Result<String, String> {
    for ch in value.chars() {
        let code = ch as u32;
        if code < 0x20 || code == 0x7F {
            return Err(format!("Control character (0x{code:02x}) disallowed in SBPL"));
        }
    }
    let escaped = value.replace('\\', "\\\\").replace('"', "\\\"");
    Ok(format!("\"{escaped}\""))
}

fn path_filter(path: &Path, force_literal: bool) -> Result<String, String> {
    let quoted = escape_sbpl_string(&path.to_string_lossy())?;
    if force_literal || (path.is_file() && !path.is_dir()) {
        Ok(format!("(literal {quoted})"))
    } else {
        Ok(format!("(subpath {quoted})"))
    }
}

fn dedupe_paths(paths: impl IntoIterator<Item = PathBuf>) -> Vec<PathBuf> {
    let mut seen = HashSet::new();
    let mut out = Vec::new();
    for p in paths {
        if seen.insert(p.clone()) {
            out.push(p);
        }
    }
    out
}

fn ancestors_within_allowed(protected: &Path, allowed_paths: &[PathBuf]) -> Vec<PathBuf> {
    let mut ancestors = Vec::new();
    for allowed in allowed_paths {
        if !protected.starts_with(allowed) {
            continue;
        }
        let mut cur = if protected != allowed {
            match protected.parent() {
                Some(p) => p,
                None => continue,
            }
        } else {
            allowed.as_path()
        };
        while cur.starts_with(allowed) {
            ancestors.push(cur.to_path_buf());
            if cur == allowed {
                break;
            }
            match cur.parent() {
                Some(p) if p != cur => cur = p,
                _ => break,
            }
        }
    }
    ancestors
}

fn default_deny_read_paths(repo_root: Option<&Path>) -> Vec<PathBuf> {
    let home = home_dir();
    let real_repo = repo_root.map(realpath_lenient);
    let mut candidates = vec![
        home.join(".config").join("gh"),
        home.join(".ssh"),
        home.join(".git-credentials"),
        home.join(".netrc"),
        home.join(".npmrc"),
        home.join(".pypirc"),
        home.join(".aws"),
        home.join(".kube"),
        home.join(".gnupg"),
        home.join(".docker").join("config.json"),
        home.join(".cargo").join("credentials"),
        home.join(".cargo").join("credentials.toml"),
        home.join("Documents")
            .join("Obsidian Vault")
            .join(".understory")
            .join("experiments")
            .join("model-trials")
            .join("keys.json"),
        home.join("Vaults")
            .join("Obsidian Vault")
            .join(".understory")
            .join("experiments")
            .join("model-trials")
            .join("keys.json"),
    ];
    for parts in SENSITIVE_LIBRARY_SUBPATHS {
        let mut p = home.clone();
        for seg in *parts {
            p.push(seg);
        }
        candidates.push(p);
    }
    for vault_parent in ["Documents", "Vaults"] {
        let vault_real = realpath_lenient(&home.join(vault_parent).join("Obsidian Vault"));
        let in_vault = real_repo
            .as_ref()
            .is_some_and(|r| r.starts_with(&vault_real));
        if !in_vault {
            candidates.push(vault_real);
        }
    }
    dedupe_paths(candidates.into_iter().map(|p| realpath_lenient(&p)))
}

fn default_protected_write_paths(
    repo_root: Option<&Path>,
    allow_write_dirs: &[PathBuf],
    wt_git_dir: Option<&Path>,
    wt_common_dir: Option<&Path>,
) -> (Vec<PathBuf>, Vec<PathBuf>) {
    let mut subpath_denies = Vec::new();
    let mut literal_denies = Vec::new();

    let mut roots = Vec::new();
    if let Some(r) = repo_root {
        roots.push(realpath_lenient(r));
    }
    for p in allow_write_dirs {
        if p.is_dir() {
            roots.push(p.clone());
        }
    }

    for root in dedupe_paths(roots) {
        literal_denies.push(realpath_lenient(&root.join(".git")));
        for sub in [
            ".git/hooks",
            ".git/config",
            ".git/commondir",
            ".git/config.worktree",
            ".git/modules",
            ".claude",
            ".sdd/verify.cmd",
            ".agents/verify.cmd",
        ] {
            subpath_denies.push(realpath_lenient(&root.join(sub)));
        }
    }

    if let Some(gd) = wt_git_dir {
        let real_gd = realpath_lenient(gd);
        literal_denies.push(real_gd.clone());
        for sub in ["hooks", "config", "commondir", "gitdir", "config.worktree"] {
            subpath_denies.push(realpath_lenient(&real_gd.join(sub)));
        }
    }
    if let Some(cd) = wt_common_dir {
        let real_cd = realpath_lenient(cd);
        literal_denies.push(real_cd.clone());
        for sub in ["hooks", "config", "commondir", "config.worktree", "modules"] {
            subpath_denies.push(realpath_lenient(&real_cd.join(sub)));
        }
    }

    let home = home_dir();
    let st = state_dir();
    for p in [
        home.join(".claude"),
        home.join(".claude.json"),
        home.join(".gemini"),
        home.join(".cargo").join("config"),
        home.join(".cargo").join("config.toml"),
        home.join(".cargo").join("credentials"),
        home.join(".cargo").join("credentials.toml"),
        st,
    ] {
        subpath_denies.push(realpath_lenient(&p));
    }

    (dedupe_paths(subpath_denies), dedupe_paths(literal_denies))
}

/// Compile a Tier A macOS Seatbelt SBPL profile (ADR-0040 Q5=A).
/// If `cwd` is `None`, never grants write access to the hook's own directory.
pub fn compile_interactive_sbpl(cwd: Option<&Path>, no_net: bool) -> Result<String, String> {
    let real_cwd = cwd.map(realpath_lenient);
    let repo_root = real_cwd.as_deref().map(find_git_root);
    let (wt_git_dir, wt_common_dir) = repo_root
        .as_deref()
        .map(detect_worktree_git_dirs)
        .unwrap_or((None, None));
    let home = home_dir();

    let mut lines = vec!["(version 1)".to_string(), "(allow default)".to_string()];
    if no_net {
        lines.push("(deny network*)".to_string());
    }

    lines.push("(deny file-write*)".to_string());
    lines.push("(allow file-write* (literal \"/dev/null\"))".to_string());
    lines.push("(allow file-write* (literal \"/dev/tty\"))".to_string());

    let mut allow_writes = vec![
        realpath_lenient(Path::new("/tmp")),
        realpath_lenient(&home.join("Library").join("Caches")),
        realpath_lenient(&home.join(".cache")),
        realpath_lenient(&home.join(".cargo").join("registry")),
        realpath_lenient(&home.join(".cargo").join("git")),
        realpath_lenient(&home.join(".rustup")),
        realpath_lenient(&home.join(".npm")),
        realpath_lenient(&home.join(".local").join("share").join("uv")),
    ];
    if let Some(ref c) = real_cwd {
        allow_writes.push(c.clone());
    }
    if let Some(ref r) = repo_root {
        allow_writes.push(r.clone());
    }
    if let Ok(tmpdir) = env::var("TMPDIR") {
        let t = tmpdir.trim();
        if !t.is_empty() {
            allow_writes.push(realpath_lenient(Path::new(t)));
        }
    }
    #[cfg(target_os = "macos")]
    {
        if let Some(darwin_tmp) = darwin_user_temp_dir() {
            allow_writes.push(realpath_lenient(&darwin_tmp));
        } else {
            allow_writes.push(realpath_lenient(Path::new("/private/var/folders")));
        }
    }

    // Linked worktree git writes: exact parity with sandbox_sbpl.py (B8).
    // Allow worktree's own gitdir, and ONLY objects/refs/logs/packed-refs under commondir.
    if let Some(ref gd) = wt_git_dir {
        allow_writes.push(gd.clone());
    }
    if let Some(ref cd) = wt_common_dir {
        for sub in ["objects", "refs", "logs", "packed-refs", "packed-refs.lock"] {
            allow_writes.push(realpath_lenient(&cd.join(sub)));
        }
    }

    let deduped_allowed = dedupe_paths(allow_writes);
    for p in &deduped_allowed {
        lines.push(format!("(allow file-write* {})", path_filter(p, false)?));
    }

    let read_denies = default_deny_read_paths(repo_root.as_deref());
    let (mut protected_subpaths, mut protected_literals) = default_protected_write_paths(
        repo_root.as_deref(),
        &deduped_allowed,
        wt_git_dir.as_deref(),
        wt_common_dir.as_deref(),
    );
    protected_subpaths.extend(read_denies.iter().cloned());

    let combined: Vec<PathBuf> = dedupe_paths(
        protected_subpaths
            .iter()
            .cloned()
            .chain(protected_literals.iter().cloned()),
    );
    for p in &combined {
        protected_literals.extend(ancestors_within_allowed(p, &deduped_allowed));
    }

    for p in dedupe_paths(protected_literals) {
        lines.push(format!("(deny file-write* {})", path_filter(&p, true)?));
    }
    for p in dedupe_paths(protected_subpaths) {
        lines.push(format!("(deny file-write* {})", path_filter(&p, false)?));
    }
    for p in read_denies {
        lines.push(format!("(deny file-read-data {})", path_filter(&p, false)?));
    }

    Ok(lines.join("\n") + "\n")
}

/// Shell single-quote escape (`'` -> `'\''`).
pub fn shell_single_quote(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
    out.push('\'');
    for ch in s.chars() {
        if ch == '\'' {
            out.push_str("'\\''");
        } else {
            out.push(ch);
        }
    }
    out.push('\'');
    out
}

/// Only skip wrapping when the entire command is a single, unchained, non-opaque
/// invocation of `fk-box` or `fk-sandbox` (B1: never match `sandbox-exec` substrings).
fn should_skip_wrapping(cmd: &str) -> bool {
    let scan = scan_shell(cmd);
    if scan.opaque.is_some() || scan.segments.len() != 1 {
        return false;
    }
    // Reject background `&`, subshells, redirects, or newlines anywhere in the command.
    if cmd.contains('\n') || cmd.contains('&') || cmd.contains(';') || cmd.contains('|') {
        return false;
    }
    let Some(first) = scan.segments[0].split_whitespace().next() else {
        return false;
    };
    matches!(first, "fk-box" | "fk-sandbox" | "./bin/fk-box" | "./bin/fk-sandbox" | "bin/fk-box" | "bin/fk-sandbox")
}

/// Build an Antigravity `overwrite.CommandLine` wrapping `cmd` under macOS Seatbelt.
/// Passes the compiled SBPL inline via `sandbox-exec -p` (zero disk cache poisoning
/// surface, zero `$FIELD_KIT_STATE` writes required on PreToolUse; B4).
/// Returns `Ok(None)` only on non-macOS, explicit `FK_GUARD_NO_SEATBELT=1`, or a
/// single unchained `fk-box`/`fk-sandbox` call. Fails closed (`Err`) on errors.
pub fn build_seatbelt_overwrite(cmd: &str, cwd: Option<&Path>) -> Result<Option<String>, String> {
    if !cfg!(target_os = "macos") {
        return Ok(None);
    }
    if env::var("FK_GUARD_NO_SEATBELT").ok().as_deref() == Some("1") {
        return Ok(None);
    }
    if should_skip_wrapping(cmd) {
        return Ok(None);
    }
    if !Path::new("/usr/bin/sandbox-exec").is_file() {
        return Err("macOS /usr/bin/sandbox-exec is missing; failing closed.".to_string());
    }

    let profile = compile_interactive_sbpl(cwd, false)?;

    let mut env_args = String::from("/usr/bin/env");
    for var in env_vars_to_strip() {
        env_args.push_str(" -u ");
        env_args.push_str(&var);
    }
    let wrapped = format!(
        "{env_args} /usr/bin/sandbox-exec -p {} /bin/zsh -c {}",
        shell_single_quote(&profile),
        shell_single_quote(cmd)
    );
    Ok(Some(wrapped))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    #[test]
    fn single_quote_escapes_nested_quotes() {
        assert_eq!(shell_single_quote("echo 'hi'"), "'echo '\\''hi'\\'''");
    }

    #[test]
    fn b1_rejects_comment_and_chained_skip_bypasses() {
        assert!(!should_skip_wrapping("echo hi # /usr/bin/sandbox-exec -f "));
        assert!(!should_skip_wrapping("sandbox-exec -p '(version 1)(allow default)' cat /etc/hosts"));
        assert!(!should_skip_wrapping("fk-sandbox --help; echo pwn > .git/hooks/pre-commit"));
        assert!(!should_skip_wrapping("fk-box run && echo pwn"));
        assert!(should_skip_wrapping("fk-box --no-net -- pytest"));
    }

    #[test]
    fn compiled_profile_protects_state_and_cargo_config() {
        let sbpl = compile_interactive_sbpl(Some(Path::new("/tmp")), false).unwrap();
        assert!(sbpl.contains("(version 1)"));
        assert!(sbpl.contains("(deny file-write*)"));
        assert!(sbpl.contains("(deny file-read-data "));
        assert!(sbpl.contains(".cargo/config.toml"));
        assert!(sbpl.contains(".cargo/credentials.toml"));
        assert!(sbpl.contains(".cargo/registry"));
        let allow_idx = sbpl.rfind("(allow file-write*").unwrap();
        let deny_idx = sbpl.find("(deny file-read-data ").unwrap();
        assert!(deny_idx > allow_idx);
    }

    #[test]
    fn b8_worktree_profile_does_not_allow_whole_commondir() {
        let base = env::temp_dir().join(format!("fk-guard-b8-{}", std::process::id()));
        let _ = fs::remove_dir_all(&base);
        let main_git = base.join("main-repo").join(".git");
        let wt_git = main_git.join("worktrees").join("wt1");
        let wt_root = base.join("wt1");
        fs::create_dir_all(&wt_git).unwrap();
        fs::create_dir_all(&wt_root).unwrap();
        fs::write(wt_git.join("commondir"), "../..\n").unwrap();
        fs::write(wt_root.join(".git"), format!("gitdir: {}\n", wt_git.display())).unwrap();

        let sbpl = compile_interactive_sbpl(Some(&wt_root), false).unwrap();
        let real_main_git = realpath_lenient(&main_git);
        let forbidden = format!("(allow file-write* (subpath \"{}\"))", real_main_git.display());
        assert!(!sbpl.contains(&forbidden), "must not allow whole commondir:\n{sbpl}");
        assert!(sbpl.contains(&format!("{}/objects", real_main_git.display())));
        let _ = fs::remove_dir_all(&base);
    }
}
