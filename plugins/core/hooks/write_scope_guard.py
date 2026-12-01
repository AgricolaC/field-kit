#!/usr/bin/env python3
"""Cross-harness PreToolUse guard for file reads, searches, and edits.

Enforces three layers for built-in file tools (which run outside OS Seatbelt):
1. Sensitive-read & sensitive-write denials (~/.config/gh/hosts*, ~/.ssh/*,
   ~/.git-credentials, ~/.netrc, and */.understory/experiments/model-trials/keys.json),
   covering direct reads, edits, and Grep/Glob/grep_search/find_by_name calls.
2. Protected-write denials (.git pointer/dir, .git/{hooks,config,commondir,
   config.worktree,modules}, linked worktree gitdir metadata, $STATE/plans/*,
   $STATE/approvals/*, $STATE/active-scopes.json).
3. Active plan-role write_scope enforcement when bound via $FIELD_KIT_PLAN_ROLE
   or $STATE/active-scopes.json (conversationId/session_id or worktree cwd).

Usage: write_scope_guard.py [claude|antigravity]   (stdin: hook JSON)
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

IS_CASE_INSENSITIVE_OS = sys.platform in ("darwin", "win32")

EDIT_TOOLS = frozenset({
    "write",
    "edit",
    "notebookedit",
    "write_file",
    "edit_file",
    "write_to_file",
    "replace_file_content",
    "multi_replace_file_content",
})
READ_TOOLS = frozenset({
    "read",
    "read_file",
    "view_file",
    "client_view_file",
})
SEARCH_TOOLS = frozenset({
    "grep",
    "glob",
    "grep_search",
    "find_by_name",
})
PATH_KEYS = (
    "file_path",
    "notebook_path",
    "targetfile",
    "target_file",
    "path",
    "absolute_path",
    "absolutepath",
)
SEARCH_PATH_KEYS = (
    "path",
    "searchpath",
    "search_path",
    "searchdirectory",
    "search_directory",
    "directory",
    "dir",
    "root",
)
GH_SENSITIVE_MARKERS = ("host", "cred", "token", "secret", "auth")
PROTECTED_GIT_SUBPATHS = frozenset({
    "hooks",
    "config",
    "commondir",
    "config.worktree",
    "modules",
    "gitdir",
})


class Deny(Exception):
    """Raised when the tool call must be blocked (fail closed)."""


def home_dir() -> Path:
    if os.environ.get("FIELD_KIT_HOME"):
        return Path(os.environ["FIELD_KIT_HOME"])
    return Path.home()


def state_dir() -> Path:
    if os.environ.get("FIELD_KIT_STATE"):
        return Path(os.environ["FIELD_KIT_STATE"])
    base = os.environ.get("XDG_STATE_HOME") or str(home_dir() / ".local" / "state")
    return Path(base) / "field-kit"


def expand_user_path(raw_path: str) -> str:
    if raw_path == "~":
        return str(home_dir())
    if raw_path.startswith("~/"):
        return str(home_dir() / raw_path[2:])
    return os.path.expanduser(raw_path)


def unquote_strict(value) -> str:
    """Unquote Antigravity double-JSON-encoded string args; fail closed on bad encoding."""
    if not isinstance(value, str):
        raise Deny(f"File-ops guard rejected non-string path argument ({type(value).__name__}).")
    if value.startswith('"'):
        try:
            decoded = json.loads(value)
        except json.JSONDecodeError as exc:
            raise Deny(f"File-ops guard rejected malformed double-encoded path ({exc}).")
        if not isinstance(decoded, str):
            raise Deny(f"File-ops guard rejected non-string decoded path ({type(decoded).__name__}).")
        if decoded.startswith('"'):
            raise Deny("File-ops guard rejected nested/unknown path encoding.")
        value = decoded
    if "\x00" in value or not value.strip():
        raise Deny("File-ops guard rejected empty or NUL-containing file path.")
    return value


def _norm_parts(path: Path, *, case_insensitive: bool) -> tuple[str, ...]:
    parts = path.parts
    if case_insensitive:
        return tuple(p.casefold() for p in parts)
    return parts


def _existing_inodes(path: Path) -> set[tuple[int, int]]:
    inodes: set[tuple[int, int]] = set()
    for candidate in (path, *path.parents):
        try:
            st = os.stat(candidate)
            inodes.add((st.st_dev, st.st_ino))
        except OSError:
            continue
    return inodes


def is_within(target: Path, parent: Path, *, case_insensitive: bool = IS_CASE_INSENSITIVE_OS) -> bool:
    """True when `target` equals `parent` or sits inside `parent`.

    Uses path-part prefix checks (case-folded on case-insensitive OSes or when
    requested) AND device/inode identity checks when `parent` exists on disk.
    """
    t_parts = _norm_parts(target, case_insensitive=case_insensitive)
    p_parts = _norm_parts(parent, case_insensitive=case_insensitive)
    if len(t_parts) >= len(p_parts) and t_parts[:len(p_parts)] == p_parts:
        return True
    try:
        p_st = os.stat(parent)
    except OSError:
        return False
    return (p_st.st_dev, p_st.st_ino) in _existing_inodes(target)


def is_same_path(a: Path, b: Path, *, case_insensitive: bool = IS_CASE_INSENSITIVE_OS) -> bool:
    if _norm_parts(a, case_insensitive=case_insensitive) == _norm_parts(b, case_insensitive=case_insensitive):
        return True
    try:
        sa, sb = os.stat(a), os.stat(b)
        return sa.st_dev == sb.st_dev and sa.st_ino == sb.st_ino
    except OSError:
        return False


def parse_payload(raw: str) -> tuple[str, object, dict]:
    if not raw or not raw.strip():
        raise Deny("File-ops guard received empty hook input (fail closed).")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise Deny(f"File-ops guard received malformed hook JSON ({exc}).")
    if not isinstance(data, dict):
        raise Deny("File-ops guard expected a JSON object on stdin.")
    call = data.get("toolCall") or data.get("tool_call")
    if isinstance(call, dict):
        name = str(call.get("name") or "").strip()
        args = call.get("args")
    else:
        name = str(data.get("tool_name") or data.get("toolName") or data.get("name") or "").strip()
        args = data.get("tool_input")
        if args is None:
            args = data.get("toolInput")
        if args is None:
            args = data.get("input")
    if not name:
        raise Deny("File-ops guard could not identify the tool name (fail closed).")
    return name, args, data


def extract_target_path(args: object, cwd: Path) -> Path:
    if not isinstance(args, dict):
        raise Deny("File-ops guard expected a JSON object for tool arguments.")
    matches: list[str] = []
    lower_map: dict[str, list[object]] = {}
    for k, v in args.items():
        if isinstance(k, str) and k.lower() in PATH_KEYS and v is not None:
            lower_map.setdefault(k.lower(), []).append(v)
    for key in PATH_KEYS:
        for raw_val in lower_map.get(key, []):
            matches.append(unquote_strict(raw_val))
    if not matches:
        raise Deny("File-ops guard found no target file path argument (fail closed).")
    resolved = [Path(os.path.realpath(cwd / expand_user_path(m))) for m in matches]
    normed = {_norm_parts(r, case_insensitive=IS_CASE_INSENSITIVE_OS) for r in resolved}
    if len(normed) > 1:
        raise Deny("File-ops guard found conflicting target path arguments (fail closed).")
    return resolved[0]


def extract_search_targets(args: object, cwd: Path) -> list[Path]:
    """Extract search base path(s) for Grep/Glob/grep_search/find_by_name; default to cwd."""
    if not isinstance(args, dict):
        raise Deny("File-ops guard expected a JSON object for search tool arguments.")
    targets: list[Path] = []
    for k, v in args.items():
        if isinstance(k, str) and k.lower() in SEARCH_PATH_KEYS and v is not None:
            val = unquote_strict(v)
            targets.append(Path(os.path.realpath(cwd / expand_user_path(val))))
    if not targets:
        targets.append(cwd)
    # Also inspect pattern/glob arguments when they explicitly traverse into a sensitive directory.
    for k, v in args.items():
        if isinstance(k, str) and k.lower() in ("pattern", "glob", "query") and isinstance(v, str):
            val = v.strip()
            if val.startswith(('"', "'")):
                try:
                    val = unquote_strict(val)
                except Deny:
                    pass
            if val.startswith(("~/", "/")) or any(
                m in val.casefold()
                for m in (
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
                )
            ):
                base = targets[0]
                if val.startswith(("~/", "/")):
                    targets.append(Path(os.path.realpath(expand_user_path(val))))
                else:
                    targets.append(Path(os.path.realpath(base / val)))
    return targets


def resolve_cwd(data: dict) -> Path:
    raw_cwd = data.get("cwd")
    if isinstance(raw_cwd, str) and raw_cwd.strip():
        return Path(os.path.realpath(expand_user_path(raw_cwd)))
    return Path(os.path.realpath(os.getcwd()))


def find_git_root(start: Path) -> Path:
    for p in (start, *start.parents):
        if (p / ".git").exists():
            return Path(os.path.realpath(p))
    return start


def linked_git_dirs(anchor: Path) -> list[Path]:
    """Return resolved gitdir and commondir paths if `anchor` sits in a linked worktree."""
    dirs: list[Path] = []
    for p in (anchor, *anchor.parents):
        dot_git = p / ".git"
        if dot_git.is_file():
            try:
                text = dot_git.read_text(encoding="utf-8", errors="replace").strip()
            except OSError:
                break
            if text.lower().startswith("gitdir:"):
                raw_gd = text.split(":", 1)[1].strip()
                gd = Path(os.path.realpath(p / raw_gd))
                dirs.append(gd)
                commondir_file = gd / "commondir"
                if commondir_file.is_file():
                    try:
                        cd_rel = commondir_file.read_text(encoding="utf-8", errors="replace").strip()
                        if cd_rel:
                            dirs.append(Path(os.path.realpath(gd / cd_rel)))
                    except OSError:
                        pass
            break
        if dot_git.is_dir():
            break
    return dirs


def check_sensitive(target: Path, *, is_search: bool = False, cwd: Path | None = None) -> None:
    home = home_dir()
    # Always compare sensitive paths case-insensitively on macOS/Windows and for
    # canonical dotfile/key names everywhere to prevent case-variant bypasses.
    ci = True

    ssh_real = Path(os.path.realpath(home / ".ssh"))
    if is_within(target, ssh_real, case_insensitive=ci) or (
        is_search and is_within(ssh_real, target, case_insensitive=ci)
    ):
        raise Deny(f"Blocked access to sensitive SSH path '{target}'.")

    for name in (".git-credentials", ".netrc", ".npmrc", ".pypirc"):
        cred_real = Path(os.path.realpath(home / name))
        if is_within(target, cred_real, case_insensitive=ci) or (
            is_search and is_within(cred_real, target, case_insensitive=ci)
        ):
            raise Deny(f"Blocked access to sensitive credential file '{target}'.")

    for rel_parts in (
        (".aws",),
        (".kube",),
        (".gnupg",),
        (".docker", "config.json"),
        ("Library", "Keychains"),
        ("Library", "Cookies"),
        ("Library", "Safari"),
        ("Library", "Mail"),
        ("Library", "Messages"),
        ("Library", "Group Containers"),
        ("Library", "Containers"),
        ("Library", "Application Support", "Google", "Chrome"),
        ("Library", "Application Support", "Arc"),
        ("Library", "Application Support", "Firefox"),
        ("Library", "Application Support", "BraveSoftware"),
        ("Library", "Application Support", "Microsoft Edge"),
    ):
        sec_real = Path(os.path.realpath(home.joinpath(*rel_parts)))
        if is_within(target, sec_real, case_insensitive=ci) or (
            is_search and is_within(sec_real, target, case_insensitive=ci)
        ):
            raise Deny(f"Blocked access to sensitive credential/personal path '{target}'.")

    for vault_parent in ("Documents", "Vaults"):
        vault_real = Path(os.path.realpath(home / vault_parent / "Obsidian Vault"))
        cwd_in_vault = cwd is not None and is_within(cwd, vault_real, case_insensitive=ci)
        if not cwd_in_vault and (
            is_within(target, vault_real, case_insensitive=ci)
            or (is_search and is_within(vault_real, target, case_insensitive=ci))
        ):
            raise Deny(
                f"Blocked direct access to Obsidian Vault '{target}' from outside the vault (use field-kit-vault MCP for scoped retrieval)."
            )

    gh_real = Path(os.path.realpath(home / ".config" / "gh"))
    if is_search and is_within(gh_real, target, case_insensitive=ci):
        raise Deny(f"Blocked search covering sensitive GitHub CLI path '{target}'.")
    if is_within(target, gh_real, case_insensitive=ci):
        fname = target.name.casefold()
        if is_search or is_same_path(target, gh_real, case_insensitive=ci) or any(
            m in fname for m in GH_SENSITIVE_MARKERS
        ):
            raise Deny(f"Blocked access to sensitive GitHub CLI path '{target}'.")

    parts_cf = tuple(p.casefold() for p in target.parts)
    if len(parts_cf) >= 4 and parts_cf[-4:] == (".understory", "experiments", "model-trials", "keys.json"):
        raise Deny(f"Blocked access to sensitive model-trials answer keys '{target}'.")

    if is_search:
        for suffix in (
            (".understory",),
            (".understory", "experiments"),
            (".understory", "experiments", "model-trials"),
        ):
            if len(parts_cf) >= len(suffix) and parts_cf[-len(suffix) :] == suffix:
                raise Deny(f"Blocked search covering sensitive model-trials store '{target}'.")
        for rel in (
            "keys.json",
            "model-trials/keys.json",
            "experiments/model-trials/keys.json",
            ".understory/experiments/model-trials/keys.json",
        ):
            candidate = target / rel
            if candidate.exists():
                cand_parts = tuple(p.casefold() for p in Path(os.path.realpath(candidate)).parts)
                if len(cand_parts) >= 4 and cand_parts[-4:] == (
                    ".understory",
                    "experiments",
                    "model-trials",
                    "keys.json",
                ):
                    raise Deny(f"Blocked search rooted above sensitive model-trials answer keys '{candidate}'.")

    for vault_parent in ("Documents", "Vaults"):
        keys_real = Path(
            os.path.realpath(
                home / vault_parent / "Obsidian Vault" / ".understory" / "experiments" / "model-trials" / "keys.json"
            )
        )
        if is_same_path(target, keys_real, case_insensitive=ci):
            raise Deny(f"Blocked access to sensitive model-trials answer keys '{target}'.")
        if is_search and (
            is_within(target, keys_real.parent, case_insensitive=ci)
            or is_within(keys_real, target, case_insensitive=ci)
        ):
            raise Deny(f"Blocked search covering sensitive model-trials answer keys '{target}'.")


def check_protected_write(target: Path, cwd: Path) -> None:
    ci = True
    parts_cf = tuple(p.casefold() for p in target.parts)
    for idx, part in enumerate(parts_cf):
        if part == ".git":
            # Block overwriting the `.git` pointer file or directory itself.
            if idx == len(parts_cf) - 1:
                raise Deny(f"Blocked protected write to git pointer/directory '{target}'.")
            if idx + 1 < len(parts_cf) and parts_cf[idx + 1] in PROTECTED_GIT_SUBPATHS:
                raise Deny(f"Blocked protected write to git metadata '{target}'.")
            if (
                idx + 3 < len(parts_cf)
                and parts_cf[idx + 1] == "worktrees"
                and parts_cf[idx + 3] in PROTECTED_GIT_SUBPATHS
            ):
                raise Deny(f"Blocked protected write to worktree git metadata '{target}'.")

    seen_dirs: set[Path] = set()
    for anchor in (cwd, target.parent):
        for gd in linked_git_dirs(anchor):
            if gd in seen_dirs:
                continue
            seen_dirs.add(gd)
            if is_same_path(target, gd, case_insensitive=ci):
                raise Deny(f"Blocked protected write to worktree git directory '{target}'.")
            for sub in PROTECTED_GIT_SUBPATHS:
                if is_within(target, gd / sub, case_insensitive=ci):
                    raise Deny(f"Blocked protected write to worktree git metadata '{target}'.")

    state_real = Path(os.path.realpath(state_dir()))
    for sub in ("plans", "approvals"):
        if is_within(target, state_real / sub, case_insensitive=ci):
            raise Deny(f"Blocked protected write to field-kit state '{target}'.")
    if is_same_path(target, state_real / "active-scopes.json", case_insensitive=ci):
        raise Deny(f"Blocked protected write to field-kit active-scopes '{target}'.")


def resolve_binding(data: dict, cwd: Path) -> tuple[str, str, Path] | None:
    env_role = os.environ.get("FIELD_KIT_PLAN_ROLE", "").strip()
    if env_role:
        parts = env_role.split("/")
        if len(parts) != 2 or not parts[0] or not parts[1]:
            raise Deny(f"Malformed FIELD_KIT_PLAN_ROLE '{env_role}'; expected '<plan_id>/<role>'.")
        env_root = os.environ.get("FIELD_KIT_REPO_ROOT", "").strip()
        repo_root = Path(os.path.realpath(expand_user_path(env_root))) if env_root else find_git_root(cwd)
        return parts[0], parts[1], repo_root

    scopes_file = state_dir() / "active-scopes.json"
    if not scopes_file.exists():
        return None
    try:
        scopes = json.loads(scopes_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise Deny(f"Unreadable active-scopes.json ({exc}); failing closed.")
    if not isinstance(scopes, dict):
        raise Deny("Invalid active-scopes.json (expected JSON object); failing closed.")

    now = time.time()
    conv_id = str(
        data.get("conversationId") or data.get("session_id") or data.get("sessionId") or ""
    ).strip()
    by_conv = scopes.get("by_conversation")
    if conv_id and isinstance(by_conv, dict):
        entry = by_conv.get(conv_id)
        if isinstance(entry, dict) and float(entry.get("expires_at") or 0) > now:
            return _extract_scope_entry(entry, cwd)

    by_wt = scopes.get("by_worktree")
    if isinstance(by_wt, dict):
        best_len = -1
        best_entry = None
        for wt_key, entry in by_wt.items():
            if not isinstance(wt_key, str) or not isinstance(entry, dict):
                continue
            if float(entry.get("expires_at") or 0) <= now:
                continue
            wt_real = Path(os.path.realpath(wt_key))
            if is_within(cwd, wt_real) and len(wt_real.parts) > best_len:
                best_len = len(wt_real.parts)
                best_entry = entry
        if best_entry is not None:
            return _extract_scope_entry(best_entry, cwd)

    return None


def _extract_scope_entry(entry: dict, cwd: Path) -> tuple[str, str, Path]:
    plan_id = entry.get("plan_id")
    role = entry.get("role")
    if not isinstance(plan_id, str) or not plan_id or not isinstance(role, str) or not role:
        raise Deny("Corrupt scope binding in active-scopes.json (missing plan_id/role).")
    raw_root = entry.get("repo_root")
    if isinstance(raw_root, str) and raw_root.strip():
        repo_root = Path(os.path.realpath(expand_user_path(raw_root)))
    else:
        repo_root = find_git_root(cwd)
    return plan_id, role, repo_root


def check_write_scope(target: Path, binding: tuple[str, str, Path]) -> None:
    plan_id, role_name, repo_root = binding
    plan_path = state_dir() / "plans" / f"{plan_id}.json"
    try:
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise Deny(f"Bound plan '{plan_id}' could not be loaded ({exc}); failing closed.")
    roles = plan.get("roles") if isinstance(plan, dict) else None
    if not isinstance(roles, list):
        raise Deny(f"Bound plan '{plan_id}' has invalid roles; failing closed.")
    role = next((r for r in roles if isinstance(r, dict) and r.get("name") == role_name), None)
    if role is None:
        raise Deny(f"Bound role '{plan_id}/{role_name}' was not found in plan '{plan_id}'.")
    scope = role.get("write_scope")
    if not isinstance(scope, list) or not all(isinstance(s, str) for s in scope):
        raise Deny(f"Bound role '{plan_id}/{role_name}' has invalid write_scope; failing closed.")
    if not scope:
        raise Deny(f"Plan role '{plan_id}/{role_name}' is a read-only role (write_scope: []); edits are blocked.")

    for entry in scope:
        if entry.startswith(("/", "~")) or ".." in Path(entry).parts:
            raise Deny(f"Bound role '{plan_id}/{role_name}' has invalid write_scope entry '{entry}'.")
        allowed_real = Path(os.path.realpath(repo_root / entry))
        if is_within(target, allowed_real):
            return

    raise Deny(
        f"Edit to '{target}' is outside write_scope {scope} for '{plan_id}/{role_name}' (repo_root: '{repo_root}')."
    )


def emit(harness: str, allow: bool, reason: str = "") -> None:
    if harness == "antigravity":
        if allow:
            # Never return "allow": Antigravity treats "allow" as auto-approval
            # past the user's permission settings. "ask" hands back cleanly.
            print(json.dumps({"decision": "ask"}))
        else:
            print(json.dumps({"decision": "deny", "reason": reason}))
        return
    if allow:
        return  # Claude Code: silent exit 0 passes through to normal permission flow
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }))


def evaluate(raw: str) -> None:
    tool, args, data = parse_payload(raw)
    tool_l = tool.lower()
    is_edit = tool_l in EDIT_TOOLS
    is_read = tool_l in READ_TOOLS
    is_search = tool_l in SEARCH_TOOLS
    if not is_edit and not is_read and not is_search:
        return

    cwd = resolve_cwd(data)
    if is_search:
        for target in extract_search_targets(args, cwd):
            check_sensitive(target, is_search=True, cwd=cwd)
        return

    target = extract_target_path(args, cwd)
    check_sensitive(target, cwd=cwd)
    if is_edit:
        check_protected_write(target, cwd)
        binding = resolve_binding(data, cwd)
        if binding is not None:
            check_write_scope(target, binding)


def _detect_harness(argv: list[str], raw: str) -> str:
    """Resolve harness strictly from CLI arg, falling back to parsed JSON structure only."""
    if "antigravity" in argv:
        return "antigravity"
    if "claude" in argv:
        return "claude"
    try:
        parsed = json.loads(raw)
    except Exception:
        return "claude"
    if isinstance(parsed, dict) and (
        isinstance(parsed.get("toolCall"), dict) or isinstance(parsed.get("tool_call"), dict)
    ):
        return "antigravity"
    return "claude"


def main(argv: list[str]) -> int:
    raw = sys.stdin.read()
    harness = _detect_harness(argv, raw)
    try:
        evaluate(raw)
        emit(harness, allow=True)
    except Deny as exc:
        emit(harness, allow=False, reason=str(exc))
    except Exception as exc:
        emit(harness, allow=False, reason=f"File-ops guard encountered an internal error ({exc}); failing closed.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
