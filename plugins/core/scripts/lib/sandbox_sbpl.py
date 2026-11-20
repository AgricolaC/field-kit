"""macOS Seatbelt (SBPL) profile compiler and credential-sanitized env builder."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
from typing import Mapping, Sequence

STRIPPED_GIT_AUTH_VARS = (
    "GH_TOKEN",
    "GITHUB_TOKEN",
    "SSH_AUTH_SOCK",
    "GIT_ASKPASS",
)
STRIPPED_API_KEY_VARS = (
    "ANTHROPIC_API_KEY",
    "OPENAI_API_KEY",
    "GEMINI_API_KEY",
    "OPENROUTER_API_KEY",
)


def state_dir() -> Path:
    """Return the field-kit state directory matching subagent_gate.py."""
    if os.environ.get("FIELD_KIT_STATE"):
        return Path(os.environ["FIELD_KIT_STATE"])
    base = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(base) / "field-kit"


def escape_sbpl_string(value: str) -> str:
    """Validate and quote a string literal for SBPL."""
    for ch in value:
        code = ord(ch)
        if code < 0x20 or code == 0x7F:
            raise ValueError(f"Control character (0x{code:02x}) is not allowed in SBPL string")
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _real_path(path: Path | str) -> Path:
    return Path(os.path.realpath(os.path.expanduser(os.fspath(path))))


def _dedupe_paths(paths: Sequence[Path]) -> list[Path]:
    seen: set[Path] = set()
    result: list[Path] = []
    for p in paths:
        if p not in seen:
            seen.add(p)
            result.append(p)
    return result


def _path_filter(path: Path) -> str:
    quoted = escape_sbpl_string(str(path))
    if os.path.isfile(path) and not os.path.isdir(path):
        return f"(literal {quoted})"
    return f"(subpath {quoted})"


def resolve_role_scope(
    plan_id: str,
    role_name: str,
    repo_root: Path,
    state_dir: Path | None = None,
) -> list[Path]:
    """Load a plan's role write_scope, validate relative entries, and resolve against repo_root."""
    if not plan_id or "/" in plan_id or "\\" in plan_id or ".." in plan_id or "\x00" in plan_id:
        raise ValueError(f"Invalid plan_id: {plan_id!r}")
    if not role_name or not role_name.strip():
        raise ValueError("role_name must be a non-empty string")

    base_state = state_dir if state_dir is not None else globals()["state_dir"]()
    plan_path = base_state / "plans" / f"{plan_id}.json"
    if not plan_path.is_file():
        raise FileNotFoundError(f"Plan '{plan_id}' not found at {plan_path}")

    try:
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Plan {plan_path} is not valid JSON: {exc}") from exc

    if not isinstance(plan, dict) or not isinstance(plan.get("roles"), list):
        raise ValueError(f"Plan {plan_path} has invalid structure")

    role = next((r for r in plan["roles"] if isinstance(r, dict) and r.get("name") == role_name), None)
    if role is None:
        raise ValueError(f"Role '{role_name}' not found in plan '{plan_id}'")

    scope = role.get("write_scope")
    if not isinstance(scope, list) or not all(isinstance(s, str) for s in scope):
        raise ValueError(f"Role '{role_name}' has invalid write_scope")

    real_repo = _real_path(repo_root)
    resolved: list[Path] = []
    for entry in scope:
        if not entry or not entry.strip() or "\x00" in entry:
            raise ValueError(f"Invalid empty or NUL write_scope entry: {entry!r}")
        if entry.startswith(("/", "~")) or os.path.isabs(entry) or ".." in Path(entry).parts:
            raise ValueError(f"write_scope path must be relative to repo_root without '..': {entry!r}")
        candidate = Path(os.path.realpath(str(real_repo / entry)))
        if not candidate.is_relative_to(real_repo):
            raise ValueError(f"write_scope entry escapes repo_root via symlink: {entry!r}")
        resolved.append(candidate)
    return _dedupe_paths(resolved)


def detect_worktree_git_dir(repo_root: Path) -> tuple[Path | None, Path | None]:
    """Detect a linked git worktree .git file and return resolved (git_dir, common_git_dir)."""
    dot_git = Path(repo_root) / ".git"
    if not dot_git.is_file():
        return None, None

    try:
        lines = dot_git.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None, None

    raw_gitdir = ""
    for line in lines:
        if line.lower().startswith("gitdir:"):
            raw_gitdir = line.split(":", 1)[1].strip()
            break
    if not raw_gitdir:
        return None, None

    git_candidate = Path(raw_gitdir)
    if not git_candidate.is_absolute():
        git_candidate = Path(repo_root) / git_candidate
    git_dir = Path(os.path.realpath(git_candidate))

    common_git_dir: Path | None = None
    commondir_file = git_dir / "commondir"
    if commondir_file.is_file():
        try:
            raw_common = commondir_file.read_text(encoding="utf-8").strip()
        except OSError:
            raw_common = ""
        if raw_common:
            common_candidate = Path(raw_common)
            if not common_candidate.is_absolute():
                common_candidate = git_dir / common_candidate
            common_git_dir = Path(os.path.realpath(common_candidate))

    return git_dir, common_git_dir


def default_deny_read_paths() -> list[Path]:
    """Return realpath-resolved default sensitive credential paths."""
    home = Path.home()
    candidates = [
        home / ".config" / "gh",
        home / ".ssh",
        home / ".git-credentials",
        home / ".netrc",
        home / "Documents" / "Obsidian Vault" / ".understory" / "experiments" / "model-trials" / "keys.json",
        home / "Vaults" / "Obsidian Vault" / ".understory" / "experiments" / "model-trials" / "keys.json",
    ]
    return _dedupe_paths([_real_path(p) for p in candidates])


def default_protected_write_paths(
    repo_root: Path | None = None,
    *,
    allow_write_dirs: Sequence[Path] = (),
    worktree_git_dir: Path | None = None,
    worktree_common_git_dir: Path | None = None,
) -> list[Path]:
    """Return realpath-resolved protected paths that must stay denied after allow rules."""
    protected: list[Path] = []
    roots_to_protect: list[Path] = []
    if repo_root is not None:
        roots_to_protect.append(_real_path(repo_root))
    for p in allow_write_dirs:
        if os.path.isdir(p):
            roots_to_protect.append(p)

    for root in _dedupe_paths(roots_to_protect):
        protected.extend([
            _real_path(root / ".git" / "hooks"),
            _real_path(root / ".git" / "config"),
            _real_path(root / ".claude"),
        ])

    if worktree_git_dir is not None:
        real_wt = _real_path(worktree_git_dir)
        protected.extend([
            _real_path(real_wt / "hooks"),
            _real_path(real_wt / "config"),
        ])
    if worktree_common_git_dir is not None:
        real_common = _real_path(worktree_common_git_dir)
        protected.extend([
            _real_path(real_common / "hooks"),
            _real_path(real_common / "config"),
        ])

    home = Path.home()
    st = state_dir()
    protected.extend([
        _real_path(home / ".claude"),
        _real_path(home / ".claude.json"),
        _real_path(st / "plans"),
        _real_path(st / "approvals"),
    ])
    return _dedupe_paths(protected)


def compile_sbpl(
    allow_write: Sequence[Path | str],
    deny_write: Sequence[Path | str] = (),
    deny_read: Sequence[Path | str] = (),
    *,
    no_net: bool = True,
    allow_local_bind: bool = False,
    allow_tmp: bool = True,
    worktree_git_dir: Path | None = None,
    worktree_common_git_dir: Path | None = None,
    repo_root: Path | None = None,
    include_defaults: bool = True,
) -> str:
    """Compile a deterministic macOS Seatbelt SBPL profile with last-rule-wins ordering."""
    lines: list[str] = [
        "(version 1)",
        "(allow default)",
    ]

    if no_net:
        lines.append("(deny network*)")
        if allow_local_bind:
            lines.append('(allow network-bind (local ip "localhost:*"))')
            lines.append('(allow network-inbound (local ip "localhost:*"))')
            lines.append('(allow network-outbound (remote ip "localhost:*"))')

    lines.append("(deny file-write*)")
    lines.append('(allow file-write* (literal "/dev/null"))')
    lines.append('(allow file-write* (literal "/dev/tty"))')

    allowed_paths: list[Path] = []
    if allow_tmp:
        allowed_paths.append(_real_path("/tmp"))
        tmpdir = os.environ.get("TMPDIR", "").strip()
        if tmpdir:
            allowed_paths.append(_real_path(tmpdir))

    real_allow_inputs = [_real_path(p) for p in allow_write]
    allowed_paths.extend(real_allow_inputs)

    real_wt_git: Path | None = _real_path(worktree_git_dir) if worktree_git_dir is not None else None
    real_wt_common: Path | None = (
        _real_path(worktree_common_git_dir) if worktree_common_git_dir is not None else None
    )
    if real_wt_git is not None and real_wt_common is None:
        commondir_file = real_wt_git / "commondir"
        if commondir_file.is_file():
            raw_common = commondir_file.read_text(encoding="utf-8").strip()
            if raw_common:
                cand = Path(raw_common)
                if not cand.is_absolute():
                    cand = real_wt_git / cand
                real_wt_common = _real_path(cand)

    if real_wt_git is not None:
        allowed_paths.append(real_wt_git)
    if real_wt_common is not None:
        allowed_paths.extend([
            _real_path(real_wt_common / "objects"),
            _real_path(real_wt_common / "refs"),
            _real_path(real_wt_common / "logs"),
        ])

    for p in _dedupe_paths(allowed_paths):
        lines.append(f"(allow file-write* {_path_filter(p)})")

    # Protected deny-write rules MUST appear AFTER all allow file-write* rules (last-rule-wins).
    protected_paths: list[Path] = []
    if include_defaults:
        protected_paths.extend(
            default_protected_write_paths(
                repo_root=repo_root,
                allow_write_dirs=real_allow_inputs,
                worktree_git_dir=real_wt_git,
                worktree_common_git_dir=real_wt_common,
            )
        )
    elif real_wt_git is not None or real_wt_common is not None:
        if real_wt_git is not None:
            protected_paths.extend([_real_path(real_wt_git / "hooks"), _real_path(real_wt_git / "config")])
        if real_wt_common is not None:
            protected_paths.extend([_real_path(real_wt_common / "hooks"), _real_path(real_wt_common / "config")])

    protected_paths.extend(_real_path(p) for p in deny_write)
    for p in _dedupe_paths(protected_paths):
        lines.append(f"(deny file-write* {_path_filter(p)})")

    read_denies: list[Path] = []
    if include_defaults:
        read_denies.extend(default_deny_read_paths())
    read_denies.extend(_real_path(p) for p in deny_read)
    for p in _dedupe_paths(read_denies):
        lines.append(f"(deny file-read-data {_path_filter(p)})")

    return "\n".join(lines) + "\n"


def build_sanitized_env(
    base_env: Mapping[str, str],
    *,
    allow_git_auth: bool = False,
    allow_api_keys: bool = False,
) -> dict[str, str]:
    """Return a copy of base_env with credential env vars stripped and git config isolated."""
    env = copy.copy(dict(base_env))
    if not allow_git_auth:
        for var in STRIPPED_GIT_AUTH_VARS:
            env.pop(var, None)
        env["GIT_CONFIG_NOSYSTEM"] = "1"
        env["GIT_CONFIG_GLOBAL"] = "/dev/null"
        env["GIT_TERMINAL_PROMPT"] = "0"
    if not allow_api_keys:
        for var in STRIPPED_API_KEY_VARS:
            env.pop(var, None)
    return env
