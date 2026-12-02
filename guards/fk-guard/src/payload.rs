//! Shared payload parser, harness detection, and POSIX-accurate canonical path helpers.

use serde_json::Value;
use std::collections::{HashSet, VecDeque};
use std::env;
use std::ffi::{CString, OsString};
use std::fs;
use std::os::unix::fs::MetadataExt;
use std::path::{Component, Path, PathBuf};

const MAX_SYMLINK_DEPTH: usize = 40;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Harness {
    Claude,
    Antigravity,
    Cursor,
}

impl Harness {
    pub fn as_str(self) -> &'static str {
        match self {
            Harness::Claude => "claude",
            Harness::Antigravity => "antigravity",
            Harness::Cursor => "cursor",
        }
    }
}

pub fn detect_harness(args: &[String], raw: &str, default_harness: Harness) -> Harness {
    for arg in args {
        match arg.as_str() {
            "antigravity" => return Harness::Antigravity,
            "claude" => return Harness::Claude,
            "cursor" => return Harness::Cursor,
            _ => {}
        }
    }
    if default_harness == Harness::Claude {
        if let Ok(Value::Object(map)) = serde_json::from_str::<Value>(raw) {
            if matches!(map.get("toolCall"), Some(Value::Object(_)))
                || matches!(map.get("tool_call"), Some(Value::Object(_)))
            {
                return Harness::Antigravity;
            }
        } else if raw.contains("\"toolCall\"") || raw.contains("\"tool_call\"") {
            return Harness::Antigravity;
        }
    }
    default_harness
}

pub fn home_dir() -> PathBuf {
    if let Ok(v) = env::var("FIELD_KIT_HOME") {
        if !v.trim().is_empty() {
            return PathBuf::from(v);
        }
    }
    if let Ok(v) = env::var("HOME") {
        if !v.trim().is_empty() {
            return PathBuf::from(v);
        }
    }
    PathBuf::from("/")
}

pub fn state_dir() -> PathBuf {
    if let Ok(v) = env::var("FIELD_KIT_STATE") {
        if !v.trim().is_empty() {
            return PathBuf::from(v);
        }
    }
    if let Ok(v) = env::var("XDG_STATE_HOME") {
        if !v.trim().is_empty() {
            return PathBuf::from(v).join("field-kit");
        }
    }
    home_dir().join(".local").join("state").join("field-kit")
}

fn lookup_user_home(user: &str) -> Option<PathBuf> {
    let c_user = CString::new(user).ok()?;
    let pw = unsafe { libc::getpwnam(c_user.as_ptr()) };
    if pw.is_null() {
        return None;
    }
    let dir_ptr = unsafe { (*pw).pw_dir };
    if dir_ptr.is_null() {
        return None;
    }
    let cstr = unsafe { std::ffi::CStr::from_ptr(dir_ptr) };
    Some(PathBuf::from(cstr.to_string_lossy().into_owned()))
}

pub fn expand_user_path(raw: &str) -> PathBuf {
    if raw == "~" {
        return home_dir();
    }
    if let Some(rest) = raw.strip_prefix("~/") {
        return home_dir().join(rest);
    }
    if let Some(after_tilde) = raw.strip_prefix('~') {
        let (user, rest) = match after_tilde.find('/') {
            Some(idx) => (&after_tilde[..idx], Some(&after_tilde[idx + 1..])),
            None => (after_tilde, None),
        };
        if !user.is_empty() {
            if let Some(uhome) = lookup_user_home(user) {
                return match rest {
                    Some(r) => uhome.join(r),
                    None => uhome,
                };
            }
        }
    }
    PathBuf::from(raw)
}

/// Resolve `path` with POSIX left-to-right symlink expansion (matching Python's
/// `os.path.realpath`): symlinks are expanded *before* any trailing `..` is
/// processed, preventing `allowed/link/../secret` from collapsing lexically.
pub fn realpath_lenient(path: &Path) -> PathBuf {
    let abs = if path.is_absolute() {
        path.to_path_buf()
    } else {
        env::current_dir()
            .unwrap_or_else(|_| PathBuf::from("/"))
            .join(path)
    };

    let mut pending: VecDeque<OsString> = VecDeque::new();
    for comp in abs.components() {
        match comp {
            Component::RootDir | Component::CurDir => {}
            Component::Prefix(p) => pending.push_back(p.as_os_str().to_os_string()),
            Component::ParentDir => pending.push_back(OsString::from("..")),
            Component::Normal(n) => pending.push_back(n.to_os_string()),
        }
    }

    let mut resolved = PathBuf::from("/");
    let mut symlinks_followed = 0usize;

    while let Some(part) = pending.pop_front() {
        if part == "." || part.is_empty() {
            continue;
        }
        if part == ".." {
            resolved.pop();
            continue;
        }
        let next = resolved.join(&part);
        match fs::symlink_metadata(&next) {
            Ok(meta) if meta.file_type().is_symlink() => {
                if symlinks_followed < MAX_SYMLINK_DEPTH {
                    if let Ok(target) = fs::read_link(&next) {
                        symlinks_followed += 1;
                        let mut target_parts: Vec<OsString> = Vec::new();
                        if target.is_absolute() {
                            resolved = PathBuf::from("/");
                        }
                        for comp in target.components() {
                            match comp {
                                Component::RootDir | Component::CurDir => {}
                                Component::Prefix(p) => {
                                    target_parts.push(p.as_os_str().to_os_string())
                                }
                                Component::ParentDir => target_parts.push(OsString::from("..")),
                                Component::Normal(n) => target_parts.push(n.to_os_string()),
                            }
                        }
                        for tp in target_parts.into_iter().rev() {
                            pending.push_front(tp);
                        }
                        continue;
                    }
                }
                resolved = next;
            }
            _ => {
                resolved = next;
            }
        }
    }

    // Best-effort final canonicalization when the resolved path exists (handles macOS APFS case).
    if let Ok(canon) = fs::canonicalize(&resolved) {
        return canon;
    }
    resolved
}

pub fn is_case_insensitive_os() -> bool {
    cfg!(any(target_os = "macos", target_os = "windows"))
}

pub fn norm_parts(path: &Path, case_insensitive: bool) -> Vec<String> {
    path.components()
        .map(|c| {
            let s = c.as_os_str().to_string_lossy().into_owned();
            if case_insensitive {
                s.to_lowercase()
            } else {
                s
            }
        })
        .collect()
}

fn existing_inodes(path: &Path) -> HashSet<(u64, u64)> {
    let mut set = HashSet::new();
    let mut cur: Option<&Path> = Some(path);
    while let Some(p) = cur {
        if let Ok(meta) = fs::metadata(p) {
            set.insert((meta.dev(), meta.ino()));
        }
        cur = p.parent();
    }
    set
}

pub fn is_within(target: &Path, parent: &Path, case_insensitive: bool) -> bool {
    let t_parts = norm_parts(target, case_insensitive);
    let p_parts = norm_parts(parent, case_insensitive);
    if t_parts.len() >= p_parts.len() && t_parts[..p_parts.len()] == p_parts[..] {
        return true;
    }
    if let Ok(p_meta) = fs::metadata(parent) {
        return existing_inodes(target).contains(&(p_meta.dev(), p_meta.ino()));
    }
    false
}

pub fn is_same_path(a: &Path, b: &Path, case_insensitive: bool) -> bool {
    if norm_parts(a, case_insensitive) == norm_parts(b, case_insensitive) {
        return true;
    }
    if let (Ok(ma), Ok(mb)) = (fs::metadata(a), fs::metadata(b)) {
        return ma.dev() == mb.dev() && ma.ino() == mb.ino();
    }
    false
}

pub fn unquote_lenient(val: &Value) -> Value {
    if let Value::String(s) = val {
        if s.len() >= 2 && s.starts_with('"') && s.ends_with('"') {
            if let Ok(decoded) = serde_json::from_str::<Value>(s) {
                return decoded;
            }
        }
    }
    val.clone()
}

pub fn unquote_strict(val: &Value) -> Result<String, String> {
    let mut s = match val {
        Value::String(s) => s.clone(),
        other => {
            return Err(format!(
                "File-ops guard rejected non-string path argument ({}).",
                value_type_name(other)
            ));
        }
    };
    if s.starts_with('"') {
        let decoded: Value = serde_json::from_str(&s)
            .map_err(|e| format!("File-ops guard rejected malformed double-encoded path ({e})."))?;
        match decoded {
            Value::String(inner) => {
                if inner.starts_with('"') {
                    return Err(
                        "File-ops guard rejected nested/unknown path encoding.".to_string()
                    );
                }
                s = inner;
            }
            other => {
                return Err(format!(
                    "File-ops guard rejected non-string decoded path ({}).",
                    value_type_name(&other)
                ));
            }
        }
    }
    if s.contains('\0') || s.trim().is_empty() {
        return Err("File-ops guard rejected empty or NUL-containing file path.".to_string());
    }
    Ok(s)
}

pub fn value_type_name(val: &Value) -> &'static str {
    match val {
        Value::Null => "NoneType",
        Value::Bool(_) => "bool",
        Value::Number(_) => "number",
        Value::String(_) => "str",
        Value::Array(_) => "list",
        Value::Object(_) => "dict",
    }
}

pub fn get_ci(map: &serde_json::Map<String, Value>, key_lower: &str) -> Option<Value> {
    for (k, v) in map {
        if k.to_ascii_lowercase() == key_lower {
            return Some(unquote_lenient(v));
        }
    }
    None
}

fn extract_cwd_str(val: &Value) -> Option<String> {
    match unquote_lenient(val) {
        Value::String(s) if !s.trim().is_empty() => Some(s.trim().to_string()),
        _ => None,
    }
}

/// Resolve `cwd` strictly from the hook payload without falling back to the
/// hook process's own working directory (which may be `~/.gemini/config/plugins/field-kit`).
pub fn resolve_cwd_optional(data: &serde_json::Map<String, Value>) -> Option<PathBuf> {
    for key in ["cwd", "Cwd"] {
        if let Some(v) = data.get(key) {
            if let Some(raw) = extract_cwd_str(v) {
                return Some(realpath_lenient(&expand_user_path(&raw)));
            }
        }
    }
    if let Some(Value::Object(call)) = data.get("toolCall").or_else(|| data.get("tool_call")) {
        if let Some(Value::Object(args)) = call.get("args") {
            for key in ["Cwd", "cwd"] {
                if let Some(v) = args.get(key) {
                    if let Some(raw) = extract_cwd_str(v) {
                        return Some(realpath_lenient(&expand_user_path(&raw)));
                    }
                }
            }
        }
    }
    None
}

pub fn resolve_cwd(data: &serde_json::Map<String, Value>) -> PathBuf {
    resolve_cwd_optional(data)
        .unwrap_or_else(|| realpath_lenient(&env::current_dir().unwrap_or_else(|_| PathBuf::from("/"))))
}

pub fn find_git_root(start: &Path) -> PathBuf {
    let mut cur: Option<&Path> = Some(start);
    while let Some(p) = cur {
        if p.join(".git").exists() {
            return realpath_lenient(p);
        }
        cur = p.parent();
    }
    start.to_path_buf()
}

/// Detect a linked worktree `.git` pointer file and return `(worktree_git_dir, common_git_dir)`.
pub fn detect_worktree_git_dirs(anchor: &Path) -> (Option<PathBuf>, Option<PathBuf>) {
    let mut cur: Option<&Path> = Some(anchor);
    while let Some(p) = cur {
        let dot_git = p.join(".git");
        if dot_git.is_file() {
            if let Ok(text) = fs::read_to_string(&dot_git) {
                for line in text.lines() {
                    let trimmed = line.trim();
                    if trimmed.len() >= 7 && trimmed[..7].eq_ignore_ascii_case("gitdir:") {
                        let raw_gd = trimmed[7..].trim();
                        if !raw_gd.is_empty() {
                            let gd_cand = Path::new(raw_gd);
                            let gd = if gd_cand.is_absolute() {
                                realpath_lenient(gd_cand)
                            } else {
                                realpath_lenient(&p.join(gd_cand))
                            };
                            let common = fs::read_to_string(gd.join("commondir"))
                                .ok()
                                .map(|s| s.trim().to_string())
                                .filter(|s| !s.is_empty())
                                .map(|cd_rel| {
                                    let cd_cand = Path::new(&cd_rel);
                                    if cd_cand.is_absolute() {
                                        realpath_lenient(cd_cand)
                                    } else {
                                        realpath_lenient(&gd.join(cd_cand))
                                    }
                                });
                            return (Some(gd), common);
                        }
                        break;
                    }
                }
            }
            break;
        }
        if dot_git.is_dir() {
            break;
        }
        cur = p.parent();
    }
    (None, None)
}

pub fn linked_git_dirs(anchor: &Path) -> Vec<PathBuf> {
    let (gd, common) = detect_worktree_git_dirs(anchor);
    let mut out = Vec::new();
    if let Some(g) = gd {
        out.push(g);
    }
    if let Some(c) = common {
        out.push(c);
    }
    out
}

pub fn write_atomic(path: &Path, content: &[u8]) -> std::io::Result<()> {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent)?;
    }
    let file_name = path
        .file_name()
        .map(|s| s.to_string_lossy().into_owned())
        .unwrap_or_else(|| "tmp".to_string());
    let tmp = path.with_file_name(format!(".{file_name}.{}.tmp", std::process::id()));
    fs::write(&tmp, content)?;
    fs::rename(&tmp, path)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::os::unix::fs::symlink;

    #[test]
    fn realpath_resolves_symlink_before_parent_dir() {
        let base = env::temp_dir().join(format!("fk-guard-b3-{}", std::process::id()));
        let _ = fs::remove_dir_all(&base);
        let secret_dir = base.join("home").join(".ssh");
        let sub_dir = secret_dir.join("sub");
        let work_dir = base.join("work").join("allowed");
        fs::create_dir_all(&sub_dir).unwrap();
        fs::create_dir_all(&work_dir).unwrap();
        let secret_file = secret_dir.join("id_ed25519");
        fs::write(&secret_file, "SECRET").unwrap();

        let link = work_dir.join("link");
        symlink(&sub_dir, &link).unwrap();

        let traversal = link.join("..").join("id_ed25519");
        let resolved = realpath_lenient(&traversal);
        let expected = fs::canonicalize(&secret_file).unwrap();
        assert_eq!(resolved, expected);

        // Also test non-existent target through symlink/..
        let nonexistent = link.join("..").join("new_key");
        let resolved_ne = realpath_lenient(&nonexistent);
        assert_eq!(resolved_ne, fs::canonicalize(&secret_dir).unwrap().join("new_key"));

        let _ = fs::remove_dir_all(&base);
    }

    #[test]
    fn resolve_cwd_unquotes_double_encoded_antigravity_cwd() {
        let val: Value = serde_json::json!({
            "toolCall": {
                "name": "run_command",
                "args": { "Cwd": "\"/tmp\"" }
            }
        });
        let cwd = resolve_cwd_optional(val.as_object().unwrap()).unwrap();
        assert_eq!(cwd, realpath_lenient(Path::new("/tmp")));
    }
}
