#!/usr/bin/env python3
"""Where is the vault? One answer, for every module that needs to ask.

`find` searches upward and reports nothing if there is no vault above the
starting point. `require` adds the resolution order callers expect from a
command line: an explicit path, then the environment (including peer
$AGENT_MEMORY_VAULT convention), then the search, then the working directory.
"""
import os
from pathlib import Path
from typing import Optional

MARKERS = (".obsidian", ".understory")
ENV_VARS = ("AGENT_MEMORY_VAULT", "GRAPHIFY_VAULT", "OBSIDIAN_VAULT_PATH", "VAULT_ROOT")
DEFAULT_VAULT = Path.home() / "Documents" / "Obsidian Vault"
_FORBIDDEN_VAULT_ROOTS = frozenset({
    Path("/").resolve(),
    Path("/Users").resolve(),
    Path.home().resolve(),
    (Path.home() / "Desktop").resolve(),
    (Path.home() / "Documents").resolve(),
    (Path.home() / "Downloads").resolve(),
    (Path.home() / "Library").resolve(),
    (Path.home() / "dev").resolve(),
})


def _reject_forbidden_root(path: Path) -> Path:
    resolved = path.resolve()
    if resolved in _FORBIDDEN_VAULT_ROOTS:
        raise ValueError(
            f"Refusing to use protected system/home directory '{resolved}' as a vault root."
        )
    return resolved


def find(start: Optional[Path] = None) -> Optional[Path]:
    """Nearest enclosing vault root, or None if the path is not inside one."""
    current = (Path(start) if start else Path.cwd()).resolve()
    home = Path.home().resolve()
    for parent in [current] + list(current.parents):
        if parent in _FORBIDDEN_VAULT_ROOTS:
            if parent == home:
                break
            continue
        if any((parent / marker).is_dir() for marker in MARKERS):
            return parent
    return None


def from_env() -> Optional[Path]:
    for name in ENV_VARS:
        value = os.environ.get(name, "").strip()
        if value:
            p = Path(value).expanduser().resolve()
            if p.is_dir() and p not in _FORBIDDEN_VAULT_ROOTS:
                return p
    return None


def global_default() -> Optional[Path]:
    """Default global vault path if it exists and contains a marker."""
    if any((DEFAULT_VAULT / marker).is_dir() for marker in MARKERS):
        return DEFAULT_VAULT
    return None


def require(explicit: Optional[str] = None, start: Optional[Path] = None, fallback_to_global: bool = False) -> Path:
    """Resolve a vault root, falling back to the working directory or global default."""
    if explicit:
        return _reject_forbidden_root(Path(explicit).expanduser())
    resolved = from_env() or find(start)
    if resolved:
        return _reject_forbidden_root(resolved)
    if fallback_to_global:
        g = global_default()
        if g:
            return _reject_forbidden_root(g)
    return _reject_forbidden_root(Path(start) if start else Path.cwd())
