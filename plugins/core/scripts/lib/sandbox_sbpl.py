"""macOS Seatbelt (SBPL) profile compiler and credential-sanitized env builder."""
from __future__ import annotations

import copy
import ctypes
import json
import os
import re
import sys
from pathlib import Path
from typing import Mapping, Sequence

STRIPPED_GIT_AUTH_VARS = (
    "GH_TOKEN",
    "GITHUB_TOKEN",
    "GH_ENTERPRISE_TOKEN",
    "SSH_AUTH_SOCK",
    "GIT_ASKPASS",
)
STRIPPED_API_KEY_VARS = (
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
)
_CREDENTIAL_KEY_RE = re.compile(
    r"(?:^|_)(?:TOKEN|API_KEY|SECRET|SECRET_KEY|PASSWORD|PASSWD|CREDENTIALS?|PRIVATE_KEY|PAT|DATABASE_URL)$"
    r"|^(?:OPENAI|ANTHROPIC|GEMINI|GOOGLE|AZURE_OPENAI|OPENROUTER|COHERE|MISTRAL|GROQ|DEEPSEEK|XAI|PERPLEXITY)_KEY$",
    re.IGNORECASE,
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


def _path_filter(path: Path, *, force_literal: bool = False) -> str:
    quoted = escape_sbpl_string(str(path))
    if force_literal or (os.path.isfile(path) and not os.path.isdir(path)):
        return f"(literal {quoted})"
    return f"(subpath {quoted})"


def _resolve_commondir(git_dir: Path) -> Path | None:
    """Resolve git_dir/commondir safely without raising on I/O errors."""
    commondir_file = git_dir / "commondir"
    if not commondir_file.is_file():
        return None
    try:
        raw_common = commondir_file.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    if not raw_common:
        return None
    candidate = Path(raw_common)
    if not candidate.is_absolute():
        candidate = git_dir / candidate
    return _real_path(candidate)


def _ancestors_within_allowed(protected: Path, allowed_paths: Sequence[Path]) -> list[Path]:
    """Return ancestors of `protected` inside any allowed path, including the allowed root itself.

    In macOS Seatbelt, renaming a directory (e.g. `mv .git .gitX` or
    `mv <allowed_root> /tmp/x`) only checks file-write* on the renamed path
    itself, not its protected descendants. Emitting `(deny file-write* (literal <ancestor>))`
    for every ancestor up to and including the allowed root prevents moving any
    containing directory while still allowing writes to sibling files inside it.
    """
    ancestors: list[Path] = []
    for allowed in allowed_paths:
        if not protected.is_relative_to(allowed):
            continue
        cur = protected.parent if protected != allowed else allowed
        while cur.is_relative_to(allowed):
            ancestors.append(cur)
            if cur == allowed or cur.parent == cur:
                break
            cur = cur.parent
    return ancestors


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
    git_dir = _real_path(git_candidate)
    common_git_dir = _resolve_commondir(git_dir)
    return git_dir, common_git_dir


SENSITIVE_LIBRARY_SUBPATHS: tuple[tuple[str, ...], ...] = (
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
)


def default_deny_read_paths(*, repo_root: Path | None = None) -> list[Path]:
    """Return realpath-resolved default sensitive credential, Library, and cross-vault paths."""
    home = Path.home()
    real_repo = _real_path(repo_root) if repo_root is not None else None
    candidates = [
        home / ".config" / "gh",
        home / ".ssh",
        home / ".git-credentials",
        home / ".netrc",
        home / ".aws",
        home / ".kube",
        home / ".gnupg",
        home / ".npmrc",
        home / ".pypirc",
        home / ".docker" / "config.json",
        *(home.joinpath(*parts) for parts in SENSITIVE_LIBRARY_SUBPATHS),
        home / "Documents" / "Obsidian Vault" / ".understory" / "experiments" / "model-trials" / "keys.json",
        home / "Vaults" / "Obsidian Vault" / ".understory" / "experiments" / "model-trials" / "keys.json",
    ]
    for vault_parent in ("Documents", "Vaults"):
        vault_real = _real_path(home / vault_parent / "Obsidian Vault")
        if real_repo is None or not real_repo.is_relative_to(vault_real):
            candidates.append(vault_real)
    return _dedupe_paths([_real_path(p) for p in candidates])


def _darwin_user_temp_dir() -> Path | None:
    """Return macOS confstr(_CS_DARWIN_USER_TEMP_DIR) when available."""
    if sys.platform != "darwin":
        return None
    try:
        libc = ctypes.CDLL(None)
        buf = ctypes.create_string_buffer(1024)
        # _CS_DARWIN_USER_TEMP_DIR == 65537 on macOS
        n = libc.confstr(65537, buf, len(buf))
        if n <= 0 or n >= len(buf):
            return None
        val = buf.value.decode("utf-8", errors="ignore").strip()
        return Path(val) if val else None
    except (OSError, AttributeError):
        return None


def _antigravity_temp_roots() -> list[Path]:
    """Return Antigravity per-command temp roots under T3 userdata."""
    roots: list[Path] = [_real_path(Path.home() / ".t3" / "userdata" / "antigravity-tmp")]
    tmpdir = os.environ.get("TMPDIR", "").strip()
    if tmpdir:
        parts = Path(tmpdir).parts
        if "antigravity-tmp" in parts:
            idx = parts.index("antigravity-tmp")
            roots.append(_real_path(Path(*parts[: idx + 1])))
    for env_key in ("ANTIGRAVITY_APP_DATA_DIR", "GEMINI_HOME"):
        raw = os.environ.get(env_key, "").strip()
        if not raw:
            continue
        parts = Path(raw).parts
        for idx in range(len(parts) - 1):
            if parts[idx] == "providers" and parts[idx + 1] == "antigravity":
                roots.append(_real_path(Path(*parts[:idx]) / "antigravity-tmp"))
                break
    return _dedupe_paths(roots)


def _default_temp_roots() -> list[Path]:
    """Return canonicalized OS and Antigravity temp roots excluded from literal denies."""
    roots: list[Path] = [_real_path("/tmp")]
    tmpdir = os.environ.get("TMPDIR", "").strip()
    if tmpdir:
        roots.append(_real_path(tmpdir))
    darwin_tmp = _darwin_user_temp_dir()
    if darwin_tmp is not None:
        roots.append(_real_path(darwin_tmp))
    elif sys.platform == "darwin":
        roots.append(_real_path("/private/var/folders"))
    roots.extend(_antigravity_temp_roots())
    return _dedupe_paths(roots)


def default_protected_write_paths(
    repo_root: Path | None = None,
    *,
    allow_write_dirs: Sequence[Path] = (),
    worktree_git_dir: Path | None = None,
    worktree_common_git_dir: Path | None = None,
    temp_roots: Sequence[Path] | None = None,
) -> tuple[list[Path], list[Path]]:
    """Return (subpath_denies, literal_denies) that must stay denied after allow rules."""
    temp_root_set = {
        _real_path(p)
        for p in (temp_roots if temp_roots is not None else _default_temp_roots())
    }
    subpath_denies: list[Path] = []
    literal_denies: list[Path] = []
    roots_to_protect: list[Path] = []
    if repo_root is not None:
        real_repo = _real_path(repo_root)
        if real_repo not in temp_root_set:
            roots_to_protect.append(real_repo)
    for p in allow_write_dirs:
        real_p = _real_path(p)
        if os.path.isdir(real_p) and real_p not in temp_root_set:
            roots_to_protect.append(real_p)

    for root in _dedupe_paths(roots_to_protect):
        # Literal deny on `.git` stops both `mv .git .gitX` in main repos and
        # overwriting the `.git` pointer file in linked worktrees, while still
        # allowing `git commit` to write index/HEAD/objects inside `.git/`.
        literal_denies.append(_real_path(root / ".git"))
        subpath_denies.extend([
            _real_path(root / ".git" / "hooks"),
            _real_path(root / ".git" / "config"),
            _real_path(root / ".git" / "commondir"),
            _real_path(root / ".git" / "config.worktree"),
            _real_path(root / ".git" / "modules"),
            _real_path(root / ".claude"),
        ])

    if worktree_git_dir is not None:
        real_wt = _real_path(worktree_git_dir)
        literal_denies.append(real_wt)
        subpath_denies.extend([
            _real_path(real_wt / "hooks"),
            _real_path(real_wt / "config"),
            _real_path(real_wt / "commondir"),
            _real_path(real_wt / "gitdir"),
            _real_path(real_wt / "config.worktree"),
        ])
    if worktree_common_git_dir is not None:
        real_common = _real_path(worktree_common_git_dir)
        literal_denies.append(real_common)
        subpath_denies.extend([
            _real_path(real_common / "hooks"),
            _real_path(real_common / "config"),
            _real_path(real_common / "commondir"),
            _real_path(real_common / "config.worktree"),
            _real_path(real_common / "modules"),
        ])

    home = Path.home()
    st = state_dir()
    subpath_denies.extend([
        _real_path(home / ".claude"),
        _real_path(home / ".claude.json"),
        _real_path(st / "plans"),
        _real_path(st / "approvals"),
        _real_path(st / "active-scopes.json"),
    ])
    return _dedupe_paths(subpath_denies), _dedupe_paths(literal_denies)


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
        real_wt_common = _resolve_commondir(real_wt_git)

    if real_wt_git is not None:
        allowed_paths.append(real_wt_git)
    if real_wt_common is not None:
        allowed_paths.extend([
            _real_path(real_wt_common / "objects"),
            _real_path(real_wt_common / "refs"),
            _real_path(real_wt_common / "logs"),
            _real_path(real_wt_common / "packed-refs"),
            _real_path(real_wt_common / "packed-refs.lock"),
        ])

    deduped_allowed = _dedupe_paths(allowed_paths)
    for p in deduped_allowed:
        lines.append(f"(allow file-write* {_path_filter(p)})")

    # Collect read denies first so every deny-read target is also write-denied
    # (prevents `mv keys.json k && cat k` when the parent directory is writable).
    read_denies: list[Path] = []
    if include_defaults:
        read_denies.extend(default_deny_read_paths(repo_root=repo_root))
    read_denies.extend(_real_path(p) for p in deny_read)
    deduped_read_denies = _dedupe_paths(read_denies)

    temp_roots = _default_temp_roots()
    temp_root_set = set(temp_roots)

    # Protected deny-write rules MUST appear AFTER all allow file-write* rules (last-rule-wins).
    protected_subpaths: list[Path] = []
    protected_literals: list[Path] = []
    if include_defaults:
        sub_d, lit_d = default_protected_write_paths(
            repo_root=repo_root,
            allow_write_dirs=real_allow_inputs,
            worktree_git_dir=real_wt_git,
            worktree_common_git_dir=real_wt_common,
            temp_roots=temp_roots,
        )
        protected_subpaths.extend(sub_d)
        protected_literals.extend(lit_d)
    elif real_wt_git is not None or real_wt_common is not None:
        if real_wt_git is not None:
            protected_literals.append(real_wt_git)
            protected_subpaths.extend([
                _real_path(real_wt_git / "hooks"),
                _real_path(real_wt_git / "config"),
                _real_path(real_wt_git / "commondir"),
                _real_path(real_wt_git / "gitdir"),
                _real_path(real_wt_git / "config.worktree"),
            ])
        if real_wt_common is not None:
            protected_literals.append(real_wt_common)
            protected_subpaths.extend([
                _real_path(real_wt_common / "hooks"),
                _real_path(real_wt_common / "config"),
                _real_path(real_wt_common / "commondir"),
                _real_path(real_wt_common / "config.worktree"),
                _real_path(real_wt_common / "modules"),
            ])

    protected_subpaths.extend(_real_path(p) for p in deny_write)
    protected_subpaths.extend(deduped_read_denies)

    # Emit literal denies on ancestors of every protected or read-denied path
    # inside any allowed directory to block directory-rename escapes (`mv`),
    # excluding temp roots so access(TMPDIR, W_OK) and access("/tmp", W_OK) succeed.
    non_temp_allowed = [p for p in deduped_allowed if p not in temp_root_set]
    for p in _dedupe_paths([*protected_subpaths, *protected_literals]):
        protected_literals.extend(_ancestors_within_allowed(p, non_temp_allowed))

    for p in _dedupe_paths(protected_literals):
        if p not in temp_root_set:
            lines.append(f"(deny file-write* {_path_filter(p, force_literal=True)})")
    for p in _dedupe_paths(protected_subpaths):
        lines.append(f"(deny file-write* {_path_filter(p)})")

    for p in deduped_read_denies:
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
        for key in list(env):
            if key.startswith(("GH_", "GITHUB_")) and _CREDENTIAL_KEY_RE.search(key):
                env.pop(key, None)
        env["GIT_CONFIG_NOSYSTEM"] = "1"
        env["GIT_CONFIG_GLOBAL"] = "/dev/null"
        env["GIT_TERMINAL_PROMPT"] = "0"
    if not allow_api_keys:
        for var in STRIPPED_API_KEY_VARS:
            env.pop(var, None)
        for key in list(env):
            if key in STRIPPED_GIT_AUTH_VARS and allow_git_auth:
                continue
            if _CREDENTIAL_KEY_RE.search(key):
                env.pop(key, None)
    return env
