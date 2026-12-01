"""Install field-kit skills and hooks into a user's Codex home."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import stat
import sys
import tempfile
import tomllib
from dataclasses import dataclass
from typing import Any


class InstallError(RuntimeError):
    """A safe installation cannot be completed without changing user data."""


@dataclass
class Report:
    changed: bool
    problems: list[str]
    actions: list[str]


def _toml_sections(text: str) -> list[tuple[int, int, str, dict[str, Any]]]:
    """Return regular table sections, ending each at any subsequent TOML table."""
    matches = list(re.finditer(r"(?m)^(\[\[.*?\]\]|\[.*?\])\s*(?:#.*)?$", text))
    sections = []
    for index, match in enumerate(matches):
        if match.group(1).startswith("[["):
            continue
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        try:
            header = tomllib.loads(match.group(1) + "\n")
        except tomllib.TOMLDecodeError:
            continue
        sections.append((match.start(), end, text[match.start():match.end()], header))
    return sections


def _table_path(header: dict[str, Any], parent: str) -> str | None:
    value: Any = header
    for part in parent.split("."):
        if not isinstance(value, dict):
            return None
        value = value.get(part)
    if isinstance(value, dict) and len(value) == 1:
        return next(iter(value))
    return None


def update_skill_config(text: str, entries: dict[str, bool]) -> str:
    """Set exact ``[[skills.config]]`` paths, retaining all other TOML."""
    try:
        tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise InstallError("Codex config.toml is invalid TOML; no changes made.") from exc

    result = text
    for skill_path, enabled in entries.items():
        if not isinstance(skill_path, str) or not Path(skill_path).is_absolute() or not skill_path.endswith("/SKILL.md") or not isinstance(enabled, bool):
            raise ValueError("skill entries must map absolute SKILL.md paths to booleans")
        headers = list(re.finditer(r"(?m)^(\[\[.*?\]\]|\[.*?\])\s*(?:#.*)?$", result))
        blocks = []
        for index, header_match in enumerate(headers):
            if header_match.group(1) != "[[skills.config]]":
                continue
            end = headers[index + 1].start() if index + 1 < len(headers) else len(result)
            start = header_match.start()
            block = result[start:end]
            try:
                parsed_block = tomllib.loads(block)
            except tomllib.TOMLDecodeError as exc:
                raise InstallError("Cannot safely inspect Codex skill config; no changes made.") from exc
            config_items = parsed_block.get("skills", {}).get("config", [])
            if config_items and config_items[0].get("path") == skill_path:
                blocks.append((start, end, header_match.end()))
        if blocks:
            for dup_start, dup_end, _ in reversed(blocks[1:]):
                result = result[:dup_start] + result[dup_end:]
            # Re-locate the first record after collapsing duplicates.
            headers = list(re.finditer(r"(?m)^(\[\[.*?\]\]|\[.*?\])\s*(?:#.*)?$", result))
            header_index = -1
            for i, candidate in enumerate(headers):
                if candidate.group(1) != "[[skills.config]]":
                    continue
                candidate_end = headers[i + 1].start() if i + 1 < len(headers) else len(result)
                parsed_candidate = tomllib.loads(result[candidate.start():candidate_end])
                candidate_items = parsed_candidate.get("skills", {}).get("config", [])
                if candidate_items and candidate_items[0].get("path") == skill_path:
                    header_index = i
                    break
            if header_index < 0:
                raise InstallError("Cannot relocate Codex skill config; no changes made.")
            header_match = headers[header_index]
            end = headers[header_index + 1].start() if header_index + 1 < len(headers) else len(result)
            start, header_end = header_match.start(), header_match.end()
            body = result[header_end:end]
            if not body.startswith(("\n", "\r")):
                body = "\n" + body
            lines = body.splitlines(keepends=True)
            enabled_indexes = [i for i, line in enumerate(lines) if re.match(r"^\s*enabled\s*=", line)]
            replacement = f"enabled = {'true' if enabled else 'false'}\n"
            if enabled_indexes:
                line = lines[enabled_indexes[0]]
                match = re.match(r"^(\s*enabled\s*=\s*)(?:true|false)(\s*(?:#.*)?)(\r?\n)?$", line)
                lines[enabled_indexes[0]] = (
                    match.group(1) + ("true" if enabled else "false") + match.group(2) + (match.group(3) or "")
                    if match else replacement
                )
                for duplicate in reversed(enabled_indexes[1:]):
                    del lines[duplicate]
            else:
                lines.append(replacement)
            result = result[:header_end] + "".join(lines) + result[end:]
        else:
            suffix = "" if not result or result.endswith("\n\n") else ("\n" if result.endswith("\n") else "\n\n")
            result += suffix + f"[[skills.config]]\npath = {json.dumps(skill_path)}\nenabled = {'true' if enabled else 'false'}\n"
    try:
        tomllib.loads(result)
    except tomllib.TOMLDecodeError as exc:
        raise InstallError("Updated Codex config.toml failed TOML validation; no changes made.") from exc
    return result


def _read(path: Path, default: str = "") -> str:
    try:
        return path.read_text()
    except FileNotFoundError:
        return default
    except OSError as exc:
        raise InstallError(f"Cannot read {path.name}; no changes made.") from exc


def _read_json(path: Path, default: Any) -> Any:
    raw = _read(path)
    if not raw:
        return default
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise InstallError(f"{path.name} is invalid JSON; no changes made.") from exc


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o600
    fd, temporary = tempfile.mkstemp(prefix=".field-kit-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as stream:
            stream.write(content)
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _is_explicit_skill(skill_md: Path) -> bool:
    text = _read(skill_md)
    match = re.match(r"^---\r?\n(.*?)\r?\n---(?:\r?\n|$)", text, re.S)
    return bool(match and re.search(r"(?m)^disable-model-invocation:\s*true\s*$", match.group(1)))


def _metadata_problems(source_root: Path) -> list[str]:
    problems = []
    for skill_md in sorted((source_root / "plugins").glob("*/skills/*/SKILL.md")):
        if not _is_explicit_skill(skill_md):
            continue
        metadata = skill_md.parent / "agents/openai.yaml"
        raw = _read(metadata)
        if not re.search(r"(?ms)^policy:\s*\n(?:[ \t]+.*\n)*?[ \t]+allow_implicit_invocation:\s*false\s*(?:\n|$)", raw):
            problems.append(f"explicit-only metadata missing or incorrect: {skill_md.parent.relative_to(source_root)}")
    return problems


def _desired_links(source_root: Path, plugins: list[str]) -> dict[str, str]:
    result = {}
    for plugin in plugins:
        plugin_dir = source_root / "plugins" / plugin
        skills_dir = plugin_dir / "skills"
        if not plugin_dir.is_dir() or not skills_dir.is_dir():
            raise InstallError(f"Plugin not found or has no skills directory: {plugin}")
        for skill_dir in sorted(skills_dir.iterdir()):
            if not skill_dir.is_dir() or not (skill_dir / "SKILL.md").is_file():
                continue
            link_name = f"field-kit--{plugin}--{skill_dir.name}"
            result[link_name] = str(skill_dir.resolve())
    return result


def _validate_previous_registry(previous: dict[str, Any]) -> dict[str, str]:
    links = previous.get("links", {})
    if not isinstance(links, dict):
        raise InstallError("field-kit.json links registry must be an object; no changes made.")
    root_raw = previous.get("root")
    if links:
        if not isinstance(root_raw, str) or not Path(root_raw).is_absolute():
            raise InstallError("field-kit.json has an invalid source root; no changes made.")
        root = Path(root_raw).resolve()
    else:
        root = Path(root_raw).resolve() if isinstance(root_raw, str) and Path(root_raw).is_absolute() else None
    name_pattern = re.compile(r"^field-kit--([a-z0-9]+(?:-[a-z0-9]+)*)--([a-z0-9]+(?:-[a-z0-9]+)*)$")
    for name, target in links.items():
        match = name_pattern.fullmatch(name) if isinstance(name, str) else None
        if not match or not isinstance(target, str) or not Path(target).is_absolute() or root is None:
            raise InstallError("field-kit.json contains an invalid managed link; no changes made.")
        expected = (root / "plugins" / match.group(1) / "skills" / match.group(2)).resolve()
        if Path(target).resolve() != expected:
            raise InstallError("field-kit.json contains an invalid managed link; no changes made.")
    managed = previous.get("managed", {})
    if isinstance(managed, dict):
        owned_links = managed.get("owned_links", [])
        if not isinstance(owned_links, list) or any(not isinstance(name, str) for name in owned_links) or not set(owned_links).issubset(links):
            raise InstallError("field-kit.json contains invalid managed link state; no changes made.")
        commands = managed.get("hook_commands", [])
        if not isinstance(commands, list):
            raise InstallError("field-kit.json contains invalid managed hook state; no changes made.")
        allowed = set()
        if root is not None:
            for relative in (
                "plugins/core/hooks/deny-dangerous.sh",
                "plugins/vault/hooks/pursuit-context.sh",
                "plugins/vault/hooks/vault-sync-check.sh",
            ):
                allowed.add(shlex.quote(str((root / relative).resolve())))
        if any(command not in allowed for command in commands):
            raise InstallError("field-kit.json contains invalid managed hook state; no changes made.")
    return links


def _mcp_section(root: Path) -> str:
    server = root / "plugins/vault/scripts/mcp_server.py"
    if server.is_file():
        return (
            "[mcp_servers.field-kit-vault]\n"
            f"command = {json.dumps(sys.executable)}\n"
            f"args = [{json.dumps(str(server.resolve()))}]\n"
            f"cwd = {json.dumps(str(root.resolve()))}\n"
        )
    understory_mcp = shutil.which("understory-mcp")
    if understory_mcp:
        return (
            "[mcp_servers.field-kit-vault]\n"
            f"command = {json.dumps(understory_mcp)}\n"
            "args = []\n"
            f"cwd = {json.dumps(str(root.resolve()))}\n"
        )
    raise InstallError("Vault MCP server ('understory-mcp') is missing; no changes made.")


def _toml_table(text: str, table_path: tuple[str, str]) -> dict[str, Any] | None:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return None
    obj = data.get(table_path[0], {})
    return obj.get(table_path[1]) if isinstance(obj, dict) else None


def _remove_table(text: str, path: tuple[str, str]) -> str:
    sections = [s for s in _toml_sections(text) if _table_path(s[3], path[0]) == path[1]]
    for start, end, _header, _parsed in reversed(sections):
        # Include one following newline when possible, without eating adjacent content.
        if end < len(text) and text[end:end + 1] == "\n":
            end += 1
        text = text[:start] + text[end:]
    return text


def _set_mcp(text: str, root: Path, selected: bool, was_managed: bool) -> tuple[str, bool]:
    if not selected and not was_managed:
        return text, False
    expected = _mcp_section(root)
    existing = _toml_table(text, ("mcp_servers", "field-kit-vault"))
    if selected:
        if existing is not None:
            expected_data = tomllib.loads(expected)["mcp_servers"]["field-kit-vault"]
            if existing != expected_data:
                raise InstallError("config.toml has a conflicting mcp_servers.field-kit-vault entry; no changes made.")
            return text, was_managed
        return text.rstrip() + ("\n\n" if text.strip() else "") + expected, True
    if was_managed and existing is not None:
        expected_data = tomllib.loads(expected)["mcp_servers"]["field-kit-vault"]
        if existing == expected_data:
            return _remove_table(text, ("mcp_servers", "field-kit-vault")), False
    return text, False


def _hook_commands(root: Path, plugins: list[str]) -> dict[str, list[tuple[str, dict[str, Any]]]]:
    result: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    if "core" in plugins:
        command_path = (root / "plugins/core/hooks/deny-dangerous.sh").resolve()
        if not command_path.is_file():
            raise InstallError("Core deny-dangerous hook source is missing; no changes made.")
        command = shlex.quote(str(command_path))
        result.setdefault("PreToolUse", []).append((command, {"matcher": "Bash"}))
    if "vault" in plugins:
        for relative in ("plugins/vault/hooks/pursuit-context.sh", "plugins/vault/hooks/vault-sync-check.sh"):
            command_path = (root / relative).resolve()
            if not command_path.is_file():
                raise InstallError(f"Vault hook source is missing: {Path(relative).name}; no changes made.")
            command = shlex.quote(str(command_path))
            result.setdefault("SessionStart", []).append((command, {}))
    return result


def _merge_hooks(data: Any, desired: dict[str, list[tuple[str, dict[str, Any]]]], old_commands: list[str]) -> tuple[dict[str, Any], list[str]]:
    if not isinstance(data, dict):
        raise InstallError("hooks.json must contain a JSON object; no changes made.")
    hooks = data.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        raise InstallError("hooks.json hooks value must be an object; no changes made.")
    # Remove commands recorded by the prior registry. Other handlers are untouched.
    for event in list(hooks):
        if not isinstance(hooks[event], list):
            raise InstallError("hooks.json event handlers must be arrays; no changes made.")
        kept = []
        for handler in hooks[event]:
            if not isinstance(handler, dict):
                kept.append(handler)
                continue
            contained = handler.get("hooks", [])
            if any(isinstance(item, dict) and item.get("command") in old_commands for item in contained):
                remaining = [item for item in contained if not (isinstance(item, dict) and item.get("command") in old_commands)]
                if remaining:
                    copy = dict(handler)
                    copy["hooks"] = remaining
                    kept.append(copy)
            else:
                kept.append(handler)
        if kept:
            hooks[event] = kept
        else:
            del hooks[event]
    commands = []
    for event, specs in desired.items():
        for command, attributes in specs:
            already_configured = any(
                isinstance(handler, dict)
                and handler.get("matcher") == attributes.get("matcher")
                and any(isinstance(item, dict) and item.get("command") == command for item in handler.get("hooks", []))
                for handler in hooks.get(event, [])
            )
            if already_configured:
                continue
            commands.append(command)
            target = {**attributes, "hooks": [{"type": "command", "command": command, "timeout": 10}]}
            hooks.setdefault(event, []).append(target)
    if not hooks:
        data.pop("hooks", None)
    return data, commands


def _format_json(data: Any) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def install(home: Path, source_root: Path, plugins: list[str], *, write: bool) -> Report:
    home = home.expanduser().resolve()
    source_root = source_root.expanduser().resolve()
    plugins = sorted(dict.fromkeys(plugins))
    if any(not re.fullmatch(r"[a-z0-9][a-z0-9-]*", p) for p in plugins):
        raise InstallError("Pass valid comma-separated plugin names.")
    links = _desired_links(source_root, plugins)
    problems = _metadata_problems(source_root)
    if problems:
        return Report(False, problems, [])

    codex_dir = home / ".codex"
    registry_path = codex_dir / "field-kit.json"
    previous = _read_json(registry_path, {})
    if not isinstance(previous, dict):
        raise InstallError("field-kit.json registry must be a JSON object; no changes made.")
    previous_links = _validate_previous_registry(previous)
    previous_managed = previous.get("managed", {})
    if not isinstance(previous_managed, dict):
        previous_managed = {}
    previous_owned_links = set(previous_managed.get("owned_links", []))

    skill_dir = home / ".agents/skills"
    desired_link_paths = {skill_dir / name: target for name, target in links.items()}
    for path, target in desired_link_paths.items():
        if os.path.lexists(path):
            if not path.is_symlink() or str(path.resolve()) != target:
                raise InstallError(f"Skill link collision at {path.name}; move it aside to install field-kit.")
    stale = set(previous_links) - set(links)
    removals: list[Path] = []
    for name in stale:
        path = skill_dir / name
        if name in previous_owned_links and os.path.islink(path) and str(path.resolve()) == str(previous_links[name]):
            removals.append(path)

    created_names = {path.name for path in desired_link_paths if not os.path.lexists(path)}
    retained_owned_names = {
        name for name in previous_owned_links.intersection(links)
        if os.path.islink(skill_dir / name) and str((skill_dir / name).resolve()) == links[name]
    }
    owned_links = sorted(created_names | retained_owned_names)

    config_path = codex_dir / "config.toml"
    config_original = _read(config_path)
    skill_entries = {str(skill_dir / name / "SKILL.md"): True for name in links}
    skill_entries.update({str(skill_dir / name / "SKILL.md"): False for name in stale})
    config_text = update_skill_config(config_original, skill_entries) if skill_entries else config_original
    mcp_managed = bool(previous_managed.get("mcp_vault", False))
    config_text, mcp_managed = _set_mcp(config_text, source_root, "vault" in plugins, mcp_managed)

    hooks_path = codex_dir / "hooks.json"
    hooks_original = _read_json(hooks_path, {})
    prior_commands = previous_managed.get("hook_commands", [])
    if not isinstance(prior_commands, list):
        prior_commands = []
    hook_data, hook_commands = _merge_hooks(hooks_original, _hook_commands(source_root, plugins), prior_commands)
    registry = {
        "root": str(source_root),
        "plugins": plugins,
        "links": links,
        "managed": {"mcp_vault": mcp_managed, "hook_commands": hook_commands, "owned_links": owned_links},
    }

    planned = []
    for path, target in desired_link_paths.items():
        if not path.is_symlink():
            planned.append(("link", path, target))
    for path in removals:
        planned.append(("unlink", path, ""))
    file_updates = {
        config_path: config_text,
        hooks_path: _format_json(hook_data),
        registry_path: _format_json(registry),
    }
    for path, content in file_updates.items():
        if _read(path) != content:
            planned.append(("file", path, content))
    if any(kind == "file" and path.is_symlink() for kind, path, _value in planned):
        raise InstallError("A managed Codex config path is a symlink; no changes made.")
    actions = [f"{kind}: {path}" for kind, path, _value in planned]
    if write and planned:
        skill_dir.mkdir(parents=True, exist_ok=True)
        for kind, path, value in planned:
            if kind == "link":
                path.symlink_to(value, target_is_directory=True)
            elif kind == "unlink":
                path.unlink()
        for kind, path, value in planned:
            if kind == "file":
                _write(path, value)
    return Report(bool(planned), [], actions)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install field-kit skills and hooks into a Codex home.")
    parser.add_argument("--home", required=True, type=Path, help="Codex user's home directory")
    parser.add_argument("--source-root", required=True, type=Path, help="field-kit source checkout")
    parser.add_argument("--plugins", required=True, help="Comma-separated plugins to enable, such as core,vault")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="Apply the installation")
    mode.add_argument("--check", action="store_true", help="Verify without changing files")
    args = parser.parse_args(argv)
    try:
        report = install(args.home, args.source_root, [p.strip() for p in args.plugins.split(",") if p.strip()], write=args.write)
    except InstallError as exc:
        print(f"setup-codex: {exc}", file=sys.stderr)
        return 2
    if report.problems:
        print("Codex setup metadata check failed:")
        for problem in report.problems:
            print(f"- {problem}")
        return 1
    if report.actions:
        print("Would change:" if not args.write else "Changed:")
        for action in report.actions:
            print(f"- {action}")
    elif args.check:
        print("Codex setup is current; no changes required.")
    else:
        print("Codex setup is current.")
    return 1 if args.check and report.changed else 0


if __name__ == "__main__":
    raise SystemExit(main())
