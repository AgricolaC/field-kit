"""vault_config.py —— Vault-owned settings over neutral engine defaults.

The engine ships no pursuit, deck, brand or course names. A vault keeps its own
choices in .understory/vault_config.json; a missing file or key means the neutral
default below. A malformed file or an unknown key raises ValueError naming the
file, so a typo never silently reverts a setting.

migrate_owner_defaults() writes the values the engine hard-coded before they
moved here, from owner_defaults.json. That file lives only in field-kit and is
never projected into a vault, so run the migration from the field-kit tree.
"""

from __future__ import annotations

import argparse
import copy
import dataclasses
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Dict

PATH = Path('.understory') / 'vault_config.json'
OWNER_DEFAULTS = Path(__file__).resolve().parent / 'owner_defaults.json'

DEFAULTS: Dict[str, Dict[str, Any]] = {
    'cockpit': {
        'pursuit-sprints': [],
        'oral-hygiene-note': 'true once done today; false if skipped',
        'effort-heading': 'Effort Telemetry',
        'include-effort-telemetry': True,
    },
    'study': {
        'slot-filters': {},
        'sort-deck': None,
        'groups-note': None,
    },
    'dashboard': {
        'port': 47321,
        'applets': [],
    },
}

# A sprint key becomes a YAML mapping key in the daily note. Starting with a letter
# keeps numbers, dates and hex out; YAML 1.1 still reads these words as booleans or null.
_KEY = re.compile(r'[a-z][a-z0-9-]*')
_APPLET_ID = re.compile(r'[a-z0-9][a-z0-9-]*')
_YAML_WORDS = frozenset({'y', 'n', 'yes', 'no', 'on', 'off', 'true', 'false', 'null'})


def _line(value):
    return isinstance(value, str) and value.strip() and '\n' not in value


def _check(section, key, value):
    """Problem with one setting, or None."""
    if (section, key) == ('cockpit', 'pursuit-sprints'):
        if not isinstance(value, list) or not all(
                isinstance(k, str) and _KEY.fullmatch(k) and k not in _YAML_WORDS for k in value):
            return ('a list of lowercase keys that start with a letter (a-z, 0-9, -) '
                    'and are not a YAML word such as yes, no, on, off, true, false or null')
    elif (section, key) in (('cockpit', 'oral-hygiene-note'), ('cockpit', 'effort-heading')):
        if not _line(value):
            return 'one non-empty line of text'
    elif (section, key) == ('cockpit', 'include-effort-telemetry'):
        if not isinstance(value, bool):
            return 'a boolean (true or false)'
    elif (section, key) == ('study', 'slot-filters'):
        if not isinstance(value, dict) or not all(
                isinstance(name, str) and name.strip() and isinstance(patterns, list) and patterns
                and all(isinstance(p, str) and p.startswith(('deck:', 'kind:')) for p in patterns)
                for name, patterns in value.items()):
            return 'a map of slot name to a list of "deck:<prefix>" or "kind:<kind>" patterns'
    elif (section, key) == ('study', 'sort-deck'):
        if value is not None and not _line(value):
            return 'a deck prefix or null'
    elif (section, key) == ('study', 'groups-note'):
        if value is not None and (not _line(value) or Path(value).is_absolute() or '..' in Path(value).parts):
            return 'a vault-relative note path or null'
    elif (section, key) == ('dashboard', 'port'):
        if isinstance(value, bool) or not isinstance(value, int) or not (1024 <= value <= 65535):
            return 'an integer TCP port between 1024 and 65535'
    elif (section, key) == ('dashboard', 'applets'):
        if not isinstance(value, list):
            return 'a list of applet objects ({id, title, path, pursuit?, mode?})'
        seen_ids = set()
        allowed_keys = {'id', 'title', 'path', 'pursuit', 'mode'}
        for entry in value:
            if not isinstance(entry, dict):
                return 'a list of applet objects ({id, title, path, pursuit?, mode?})'
            unknown = set(entry) - allowed_keys
            if unknown:
                return f'applet objects with only keys {sorted(allowed_keys)}; got unknown {sorted(unknown)}'
            aid = entry.get('id')
            if not isinstance(aid, str) or not _APPLET_ID.fullmatch(aid):
                return 'applet objects with lowercase slug "id" ([a-z0-9][a-z0-9-]*)'
            if aid in seen_ids:
                return f'applet objects with unique "id" values (duplicate {aid!r})'
            seen_ids.add(aid)
            if not _line(entry.get('title')):
                return 'applet objects with a non-empty single-line "title"'
            raw_path = entry.get('path')
            if not _line(raw_path) or Path(raw_path).is_absolute() or '..' in Path(raw_path).parts:
                return 'applet objects with a vault-relative "path" containing no ".."'
            pursuit = entry.get('pursuit')
            if pursuit is not None and not _line(pursuit):
                return 'applet objects with an optional single-line "pursuit" or null'
            mode = entry.get('mode', 'iframe')
            if mode not in ('iframe', 'tab'):
                return 'applet objects with "mode" equal to "iframe" or "tab"'
    return None


def _validate(raw, where):
    if not isinstance(raw, dict):
        raise ValueError(f'{where}: the top level must be an object')
    for section, values in raw.items():
        if section not in DEFAULTS:
            raise ValueError(f'{where}: unknown section {section!r}; known: {", ".join(DEFAULTS)}')
        if not isinstance(values, dict):
            raise ValueError(f'{where}: section {section} must be an object')
        for key, value in values.items():
            if key not in DEFAULTS[section]:
                raise ValueError(f'{where}: unknown key {section}.{key}; known: {", ".join(DEFAULTS[section])}')
            problem = _check(section, key, value)
            if problem:
                raise ValueError(f'{where}: {section}.{key} must be {problem}')
    return raw


def _read(vault):
    path = Path(vault) / PATH
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as error:
        raise ValueError(f'{path}: not valid JSON ({error})') from error
    return _validate(raw, path)


def load(vault) -> Dict[str, Dict[str, Any]]:
    """Every setting: the vault's value where it sets one, else the neutral default."""
    config = copy.deepcopy(DEFAULTS)
    for section, values in _read(vault).items():
        config[section].update(copy.deepcopy(values))
    return config


def study_params(config, params):
    """`params` with the vault's slot filters added (a vault slot replaces a same-named one)."""
    extra = {name: tuple(patterns) for name, patterns in config['study']['slot-filters'].items()}
    if not extra:
        return params
    return dataclasses.replace(params, slot_filters={**params.slot_filters, **extra})


def migrate_owner_defaults(vault, dry_run=True) -> Dict[str, Any]:
    """Write the values the engine used before they moved to vault config.

    Only keys the vault has not set are written; an existing value is kept and
    listed under `kept`. With dry_run (the default) nothing is written.
    """
    if not OWNER_DEFAULTS.is_file():
        raise FileNotFoundError(f'{OWNER_DEFAULTS.name} is not beside {Path(__file__).name}; '
                                'it lives only in field-kit, so run the migration from the field-kit tree')
    owner = _validate(json.loads(OWNER_DEFAULTS.read_text(encoding='utf-8')), OWNER_DEFAULTS)
    path = Path(vault) / PATH
    current = _read(vault)
    write: Dict[str, Dict[str, Any]] = {}
    kept = []
    for section, values in owner.items():
        for key, value in values.items():
            if key in current.get(section, {}):
                kept.append(f'{section}.{key}')
            else:
                write.setdefault(section, {})[key] = value
    if write and not dry_run:
        merged = copy.deepcopy(current)
        for section, values in write.items():
            merged.setdefault(section, {}).update(values)
        _validate(merged, path)
        path.parent.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=path.parent, prefix='.' + path.name)
        try:
            with os.fdopen(handle, 'w', encoding='utf-8', newline='\n') as stream:
                stream.write(json.dumps(merged, indent=2, ensure_ascii=False) + '\n')
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
    return {'path': str(path), 'dry_run': dry_run, 'write': write, 'kept': kept}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='Vault-owned settings (.understory/vault_config.json).')
    commands = parser.add_subparsers(dest='command', required=True)
    migrate = commands.add_parser('migrate', help="write the engine's former built-in values (dry run unless --write)")
    migrate.add_argument('--vault', required=True, help='vault root')
    migrate.add_argument('--write', action='store_true', help='apply; without it nothing is written')
    args = parser.parse_args(argv)
    try:
        report = migrate_owner_defaults(args.vault, dry_run=not args.write)
    except (OSError, ValueError) as error:
        print(json.dumps({'ok': False, 'error': str(error)}, ensure_ascii=False))
        return 1
    print(json.dumps({'ok': True, **report}, indent=2, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
