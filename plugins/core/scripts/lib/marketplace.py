#!/usr/bin/env python3
"""marketplace -- domain model and discovery engine for field-kit marketplace.

Authoritative module for marketplace discovery, plugin/skill reflection,
settings precedence resolution, and session attention cost calculation.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
import re
import os
import sys

if sys.version_info < (3, 11):
    sys.exit("run with Python >= 3.11, e.g. /opt/homebrew/bin/python3")

import tomllib
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class Skill:
    name: str
    plugin: str
    path: Path
    description: str
    deferred: bool


@dataclass(frozen=True)
class Plugin:
    name: str
    source_dir: Path
    enabled: bool
    skills: List[Skill]

    @property
    def routed_chars(self) -> int:
        return sum(len(s.name) + len(s.description) for s in self.skills if not s.deferred)

    @property
    def explicit_chars(self) -> int:
        return sum(len(s.name) + len(s.description) for s in self.skills if s.deferred)

    @property
    def total_chars(self) -> int:
        return sum(len(s.name) + len(s.description) for s in self.skills)


@dataclass(frozen=True)
class CostReport:
    total_plugins: int
    enabled_plugins: int
    total_skills: int
    always_on_skills: int
    always_on_chars: int
    estimated_tokens: int


BLOCK_SCALAR = (">", ">-", ">+", "|", "|-", "|+")


def _read_block_scalar(marker: str, lines: List[str], start: int) -> Tuple[str, int]:
    """Consume an indented block scalar body, returning it and the line after it.

    A description written as `>` is worth what its body is worth. Reporting the
    marker instead priced four skills at one char apiece while they carried a
    thousand each, so the router's cost report understated them by 3,297 chars.
    """
    body: List[str] = []
    i = start
    while i < len(lines):
        line = lines[i]
        if line.strip() and not line.startswith((" ", "\t")):
            break
        body.append(line)
        i += 1
    while body and not body[-1].strip():
        body.pop()
    if not body:
        return "", i
    indent = min(len(b) - len(b.lstrip()) for b in body if b.strip())
    stripped = [b[indent:].rstrip() if b.strip() else "" for b in body]

    if marker.startswith("|"):
        return "\n".join(stripped), i

    # Folded: newlines inside a paragraph become spaces, blank lines stay breaks.
    out, para = [], []
    for s in stripped:
        if s:
            para.append(s)
        elif para:
            out.append(" ".join(para))
            para = []
    if para:
        out.append(" ".join(para))
    return "\n".join(out), i


def parse_frontmatter(text: str) -> Dict[str, str]:
    """Extract top-level key-value pairs from YAML frontmatter without external YAML parser."""
    match = re.match(r"^---\r?\n(.*?)\r?\n---(?:\r?\n|$)", text, re.S)
    if not match:
        return {}
    out: Dict[str, str] = {}
    lines = match.group(1).splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if ":" not in line or line.startswith((" ", "\t", "-")):
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        if value in BLOCK_SCALAR:
            out[key.strip()], i = _read_block_scalar(value, lines, i)
        else:
            out[key.strip()] = value.strip("\"'")
    return out


def frontmatter(path: Path) -> Dict[str, str]:
    """Extract frontmatter metadata from a file path."""
    try:
        return parse_frontmatter(path.read_text(errors="replace"))
    except OSError:
        return {}


def marketplace_name(root: Optional[Path] = None) -> str:
    """Read the marketplace name from root's marketplace.json, or fallback to root's name."""
    target_root = (root if root is not None else Path.cwd()).resolve()
    manifest = target_root / ".claude-plugin" / "marketplace.json"
    if manifest.is_file():
        try:
            return json.loads(manifest.read_text()).get("name", target_root.name)
        except (json.JSONDecodeError, OSError):
            pass
    return target_root.name


def detect_harness(harness: Optional[str] = None) -> str:
    """Select a harness explicitly, or recognize Codex only in Codex sessions."""
    if harness is not None:
        if harness not in {"claude", "codex"}:
            raise ValueError("harness must be 'claude' or 'codex'")
        return harness
    return "codex" if os.environ.get("CODEX_THREAD_ID") or os.environ.get("CODEX_HOME") else "claude"


def _toml(path: Path) -> dict:
    try:
        return tomllib.loads(path.read_text())
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ValueError(f"cannot read valid Codex config {path}: {exc}") from exc


def _git_root(cwd: Path) -> Optional[Path]:
    """Return the nearest Git worktree root, or None outside a repository."""
    for path in (cwd, *cwd.parents):
        marker = path / ".git"
        if marker.is_dir() or marker.is_file():
            return path.resolve()
    return None


def _skill_config_layer(data: dict, source: Path) -> Optional[Dict[str, bool]]:
    skills_section = data.get("skills", {})
    if not isinstance(skills_section, dict):
        raise ValueError(f"malformed skills section in {source}; expected [skills.config] tables")
    if "config" not in skills_section:
        return None
    config_entries = skills_section["config"]
    if not isinstance(config_entries, list):
        raise ValueError(f"malformed skills.config in {source}; expected an array of tables")
    state: Dict[str, bool] = {}
    for entry in config_entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str) or not isinstance(entry.get("enabled"), bool):
            raise ValueError(f"malformed skills.config entry in {source}; expected path and boolean enabled")
        p = Path(entry["path"]).expanduser()
        if not p.is_absolute():
            p = source.parent / p
        absolute = Path(os.path.abspath(p))
        if absolute.is_dir():
            absolute = absolute / "SKILL.md"
        state[str(absolute)] = entry["enabled"]
    return state


def _codex_config_records(home: Path, cwd: Path) -> Dict[str, bool]:
    """Return effective native records; each project array replaces its parent."""
    user_config = home / ".codex" / "config.toml"
    user_data = _toml(user_config) if user_config.is_file() else {}
    state = _skill_config_layer(user_data, user_config) or {}

    repo_root = _git_root(cwd)
    if repo_root is None:
        return state
    projects = user_data.get("projects", {})
    if not isinstance(projects, dict):
        raise ValueError(f"malformed projects section in {user_config}; expected project tables")
    trust_entry = next((value for key, value in projects.items()
                        if isinstance(key, str) and Path(key).expanduser().resolve() == repo_root), None)
    if trust_entry is None:
        return state  # Trust cannot be inferred from project files alone.
    if not isinstance(trust_entry, dict):
        raise ValueError(f"malformed trust entry for {repo_root} in {user_config}")
    trust = trust_entry.get("trust_level")
    if trust == "untrusted":
        return state
    if trust != "trusted":
        return state

    repo_dirs = []
    for path in (cwd, *cwd.parents):
        repo_dirs.append(path)
        if path.resolve() == repo_root:
            break
    for directory in reversed(repo_dirs):
        source = directory / ".codex" / "config.toml"
        if not source.is_file():
            continue
        data = _toml(source)
        layer = _skill_config_layer(data, source)
        if layer is not None:
            state = layer
    return state


def _codex_config_entries(home: Path, cwd: Path) -> Dict[str, bool]:
    """Map effective Codex paths to source-canonical paths for linked discovery."""
    entries = {}
    for path, enabled in _codex_config_records(home, cwd).items():
        resolved = Path(path).resolve()
        if resolved.is_dir():
            resolved = resolved / "SKILL.md"
        entries[str(resolved)] = enabled
    return entries


def _codex_root(home: Path) -> Tuple[Path, dict]:
    registry_path = home / ".codex" / "field-kit.json"
    if not registry_path.is_file():
        raise ValueError(f"Codex field-kit registry not found: {registry_path}")
    try:
        registry = json.loads(registry_path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read valid Codex field-kit registry {registry_path}: {exc}") from exc
    root_value = registry.get("root") if isinstance(registry, dict) else None
    if not isinstance(root_value, str) or not Path(root_value).is_absolute():
        raise ValueError(f"{registry_path} must contain an absolute root")
    root = Path(root_value).resolve()
    if not (root / ".claude-plugin" / "marketplace.json").is_file():
        raise ValueError(f"Codex field-kit root is not a supported marketplace: {root}")
    return root, registry


def _codex_explicit_only(skill_dir: Path) -> bool:
    """Codex routing policy comes from agents/openai.yaml, not SKILL.md metadata."""
    policy = skill_dir / "agents" / "openai.yaml"
    if not policy.exists():
        return False
    try:
        text = policy.read_text()
    except OSError as exc:
        raise ValueError(f"cannot read Codex skill policy {policy}: {exc}") from exc
    if re.search(r"^(?:interface|policy):[ \t]*\S.*$", text, re.M):
        raise ValueError(f"malformed Codex skill policy {policy}")
    policy_lines = re.findall(r"^\s*allow_implicit_invocation\s*:\s*(.*?)\s*$", text, re.M)
    if len(policy_lines) > 1:
        raise ValueError(f"duplicate allow_implicit_invocation in {policy}")
    if policy_lines:
        value = policy_lines[0].split("#", 1)[0].strip().lower()
        if value not in {"true", "false"}:
            raise ValueError(f"malformed allow_implicit_invocation in {policy}")
        return value == "false"
    return False


def enabled_map(
    market: str,
    root: Optional[Path] = None,
    cwd: Optional[Path] = None,
    home: Optional[Path] = None,
) -> Dict[str, bool]:
    """Resolve enabledPlugins across settings sources, lowest precedence first.

    Precedence order:
      1. ~/.claude/settings.json
      2. <root>/.claude/settings.json (if root != cwd)
      3. <root>/.claude/settings.local.json (if root != cwd)
      4. <cwd>/.claude/settings.json
      5. <cwd>/.claude/settings.local.json
    """
    home_dir = home if home is not None else Path.home()
    target_cwd = (cwd if cwd is not None else Path.cwd()).resolve()
    target_root = (root if root is not None else target_cwd).resolve()

    sources: List[Path] = [home_dir / ".claude" / "settings.json"]
    if target_root != target_cwd:
        sources.append(target_root / ".claude" / "settings.json")
        sources.append(target_root / ".claude" / "settings.local.json")
    sources.append(target_cwd / ".claude" / "settings.json")
    sources.append(target_cwd / ".claude" / "settings.local.json")

    state: Dict[str, bool] = {}
    seen_paths = set()

    for source in sources:
        try:
            resolved = source.resolve()
        except OSError:
            resolved = source
        if resolved in seen_paths:
            continue
        seen_paths.add(resolved)

        if not source.is_file():
            continue
        try:
            data = json.loads(source.read_text())
        except (json.JSONDecodeError, OSError):
            continue

        for key, value in (data.get("enabledPlugins") or {}).items():
            name, sep, source_market = key.partition("@")
            if sep:
                if source_market == market:
                    state[name] = bool(value)
            else:
                state[name] = bool(value)
    return state


class Marketplace:
    """Authoritative domain module for field-kit marketplace inspection."""

    def __init__(
        self,
        root: Path,
        name: str,
        plugins_dir: Path,
        plugins: List[Plugin],
        enabled_state: Dict[str, bool],
    ):
        self._root = root
        self._name = name
        self._plugins_dir = plugins_dir
        self._plugins = plugins
        self._plugins_by_name = {p.name: p for p in plugins}
        self._enabled_state = enabled_state

    @property
    def root(self) -> Path:
        return self._root

    @property
    def name(self) -> str:
        return self._name

    @property
    def plugins_dir(self) -> Path:
        return self._plugins_dir

    @classmethod
    def discover(
        cls,
        root: Optional[Path] = None,
        cwd: Optional[Path] = None,
        home: Optional[Path] = None,
        harness: Optional[str] = None,
    ) -> "Marketplace":
        """Locate marketplace root and instantiate populated Marketplace."""
        target_cwd = (cwd if cwd is not None else Path.cwd()).resolve()
        target_home = (home if home is not None else Path.home()).resolve()
        # Library callers retain the historical Claude default. Runtime entry
        # points call detect_harness() and pass the result explicitly.
        selected_harness = detect_harness(harness if harness is not None else "claude")
        if selected_harness == "codex":
            return cls._discover_codex(root, target_cwd, target_home)

        # Deterministic upward discovery
        discovered_root: Optional[Path] = None
        if root is not None:
            resolved_root = Path(root).resolve()
            if (resolved_root / ".claude-plugin" / "marketplace.json").is_file() or (resolved_root / "plugins").is_dir():
                discovered_root = resolved_root
            else:
                curr = resolved_root
                for p in [curr, *curr.parents]:
                    if (p / ".claude-plugin" / "marketplace.json").is_file():
                        discovered_root = p
                        break
                if discovered_root is None:
                    discovered_root = resolved_root
        else:
            curr = target_cwd
            for p in [curr, *curr.parents]:
                if (p / ".claude-plugin" / "marketplace.json").is_file():
                    discovered_root = p
                    break
            if discovered_root is None:
                for p in [curr, *curr.parents]:
                    if (p / "plugins").is_dir() and (p / ".claude-plugin").is_dir():
                        discovered_root = p
                        break
            if discovered_root is None:
                # Search upward from this file's location as fallback
                here = Path(__file__).resolve()
                for p in here.parents:
                    if (p / ".claude-plugin" / "marketplace.json").is_file():
                        discovered_root = p
                        break
            if discovered_root is None:
                discovered_root = target_cwd

        m_name = marketplace_name(discovered_root)
        m_enabled = enabled_map(m_name, root=discovered_root, cwd=target_cwd, home=home)
        plugins_base = discovered_root / "plugins"

        manifest_file = discovered_root / ".claude-plugin" / "marketplace.json"
        plugin_dirs: Dict[str, Path] = {}
        if manifest_file.is_file():
            try:
                m_data = json.loads(manifest_file.read_text())
                for entry in m_data.get("plugins", []):
                    if isinstance(entry, dict) and "name" in entry:
                        pname = entry["name"]
                        psource = entry.get("source", f"./plugins/{pname}")
                        pdir = (discovered_root / psource).resolve()
                        if pdir.is_dir():
                            plugin_dirs[pname] = pdir
            except (json.JSONDecodeError, OSError):
                pass

        if plugins_base.is_dir():
            for d in sorted(plugins_base.iterdir()):
                if d.is_dir() and (d / "skills").is_dir() and d.name not in plugin_dirs:
                    plugin_dirs[d.name] = d.resolve()

        plugins: List[Plugin] = []
        for pname in sorted(plugin_dirs.keys()):
            pdir = plugin_dirs[pname]
            skills_dir = pdir / "skills"
            skills: List[Skill] = []
            if skills_dir.is_dir():
                for skill_dir in sorted(skills_dir.iterdir()):
                    skill_manifest = skill_dir / "SKILL.md"
                    if not skill_manifest.is_file():
                        continue
                    meta = frontmatter(skill_manifest)
                    s_name = meta.get("name") or skill_dir.name
                    s_desc = meta.get("description", "")
                    s_deferred = meta.get("disable-model-invocation", "").lower() == "true"
                    skills.append(
                        Skill(
                            name=s_name,
                            plugin=pname,
                            path=skill_manifest,
                            description=s_desc,
                            deferred=s_deferred,
                        )
                    )
            is_on = bool(m_enabled.get(pname, False))
            plugins.append(
                Plugin(
                    name=pname,
                    source_dir=pdir,
                    enabled=is_on,
                    skills=skills,
                )
            )

        return cls(
            root=discovered_root,
            name=m_name,
            plugins_dir=plugins_base,
            plugins=plugins,
            enabled_state=m_enabled,
        )

    @classmethod
    def _discover_codex(cls, root: Optional[Path], cwd: Path, home: Path) -> "Marketplace":
        source_root, registry = _codex_root(home)
        if root is not None and Path(root).resolve() != source_root:
            raise ValueError(f"Codex registry points to {source_root}, not requested marketplace {Path(root).resolve()}")
        selected = registry.get("plugins", [])
        links = registry.get("links", {})
        if not isinstance(selected, list) or not all(isinstance(x, str) for x in selected):
            raise ValueError("Codex field-kit registry plugins must be an array of plugin names")
        if not isinstance(links, dict):
            raise ValueError("Codex field-kit registry links must be an object")
        for plugin in selected:
            if not (source_root / "plugins" / plugin / "skills").is_dir():
                raise ValueError(f"Codex field-kit registry selects missing plugin: {plugin}")
        for name, target in links.items():
            match = re.fullmatch(r"field-kit--([A-Za-z0-9_-]+)--([A-Za-z0-9_-]+)", name) if isinstance(name, str) else None
            if not match or not isinstance(target, str) or not Path(target).is_absolute():
                raise ValueError("Codex field-kit registry contains a malformed managed skill link")
            plugin, slug = match.groups()
            expected = source_root / "plugins" / plugin / "skills" / slug
            if Path(target).resolve() != expected.resolve():
                raise ValueError(f"Codex field-kit registry link {name} does not point into its source root")

        skill_dirs: Dict[Tuple[str, str], Path] = {}
        link_dirs = [home / ".agents" / "skills"]
        # Project links are discoverable only inside the current Git worktree.
        # Without a worktree root, inspect only the current directory.
        repo_root = _git_root(cwd)
        project_dirs = []
        for path in (cwd, *cwd.parents):
            project_dirs.append(path)
            if repo_root is None or path.resolve() == repo_root:
                break
        link_dirs.extend(p / ".agents" / "skills" for p in project_dirs)
        for directory in link_dirs:
            if not directory.is_dir():
                continue
            for link in sorted(directory.iterdir()):
                match = re.fullmatch(r"field-kit--([A-Za-z0-9_-]+)--([A-Za-z0-9_-]+)", link.name)
                if not match or not link.is_symlink():
                    continue
                plugin, slug = match.groups()
                try:
                    target = link.resolve(strict=True)
                except OSError:
                    continue
                if not target.is_dir() or not (target / "SKILL.md").is_file():
                    continue
                expected = source_root / "plugins" / plugin / "skills" / slug
                if target != expected.resolve():
                    continue
                skill_dirs[(plugin, slug)] = target

        # Registry links are an ownership record and must agree with any
        # discoverable user link. Broken or stale records are simply not live.
        for name, target_value in links.items():
            match = re.fullmatch(r"field-kit--([A-Za-z0-9_-]+)--([A-Za-z0-9_-]+)", name)
            if not match or not isinstance(target_value, str):
                continue
            plugin, slug = match.groups()
            expected = source_root / "plugins" / plugin / "skills" / slug
            user_link = home / ".agents" / "skills" / name
            if user_link.is_symlink():
                try:
                    if user_link.resolve(strict=True) == Path(target_value).resolve() == expected.resolve():
                        skill_dirs[(plugin, slug)] = expected.resolve()
                except OSError:
                    pass

        config = _codex_config_entries(home, cwd)
        plugins: List[Plugin] = []
        enabled: Dict[str, bool] = {}
        plugin_names = set(selected) | {plugin for plugin, _ in skill_dirs}
        for plugin in sorted(plugin_names):
            pdir = (source_root / "plugins" / plugin).resolve()
            skills: List[Skill] = []
            for (linked_plugin, slug), skill_dir in sorted(skill_dirs.items()):
                if linked_plugin != plugin:
                    continue
                skill_file = skill_dir / "SKILL.md"
                if config.get(str(skill_file.resolve()), True) is False:
                    continue
                meta = frontmatter(skill_file)
                skills.append(Skill(
                    name=meta.get("name") or slug,
                    plugin=plugin,
                    path=skill_file,
                    description=meta.get("description", ""),
                    deferred=_codex_explicit_only(skill_dir),
                ))
            is_on = bool(skills)
            enabled[plugin] = is_on
            plugins.append(Plugin(plugin, pdir, is_on, skills))
        return cls(source_root, marketplace_name(source_root), source_root / "plugins", plugins, enabled)

    def skills(self, include_deferred: bool = True) -> List[Skill]:
        """Return all discovered skills across plugins."""
        result: List[Skill] = []
        for p in self._plugins:
            for s in p.skills:
                if include_deferred or not s.deferred:
                    result.append(s)
        return result

    def plugins(self) -> List[Plugin]:
        """Return all discovered plugins with enabled status."""
        return list(self._plugins)

    def plugin(self, name: str) -> Optional[Plugin]:
        """Return a single plugin by name, if discovered."""
        return self._plugins_by_name.get(name)

    def is_enabled(self, plugin_name: str) -> bool:
        """Check if a plugin is currently enabled under settings precedence."""
        return bool(self._enabled_state.get(plugin_name, False))

    def cost_summary(self) -> CostReport:
        """Compute attention costs and description token overhead."""
        total_p = len(self._plugins)
        enabled_p = sum(1 for p in self._plugins if p.enabled)
        all_skills = self.skills(include_deferred=True)
        total_s = len(all_skills)
        active_skills = [s for s in self.skills(include_deferred=False) if self.is_enabled(s.plugin)]
        always_on_s = len(active_skills)
        always_on_c = sum(len(s.name) + len(s.description) for s in active_skills)
        est_tokens = int(round(always_on_c / 4.0)) if always_on_c > 0 else 0

        return CostReport(
            total_plugins=total_p,
            enabled_plugins=enabled_p,
            total_skills=total_s,
            always_on_skills=always_on_s,
            always_on_chars=always_on_c,
            estimated_tokens=est_tokens,
        )


def collect_skills(root: Optional[Path] = None) -> List[Skill]:
    """Backward-compatibility seam for legacy callers."""
    return Marketplace.discover(root).skills(include_deferred=True)


def collect(root: Optional[Path] = None):
    """Backward-compatibility seam for legacy callers."""
    m = Marketplace.discover(root)
    plugins_data = []
    for p in m.plugins():
        skills_tuple = [(s.name, s.description, s.deferred) for s in p.skills]
        plugins_data.append((p.name, p.enabled if p.name in m._enabled_state else None, skills_tuple))
    return m.name, plugins_data
