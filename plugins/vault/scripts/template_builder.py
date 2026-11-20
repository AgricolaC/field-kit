#!/usr/bin/env python3
"""Build the Turkish starter from explicit source manifests, never from a user vault."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

from projection import EXPECTED_SYNC_FILES

SCRIPTS = Path(__file__).resolve().parent
PLUGIN = SCRIPTS.parent
TEMPLATE = PLUGIN / 'template'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_release(destination, template=TEMPLATE, engine_files=EXPECTED_SYNC_FILES, language='tr'):
    """Copy the template's assets and skills and `engine_files` into `destination`.

    The defaults are the Turkish starter with the full engine. Pass
    projection.CORE_SYNC_FILES to leave the telemetry engine out.
    """
    destination, template = Path(destination).resolve(), Path(template)
    if destination.exists() and any(destination.iterdir()):
        raise ValueError('Hedef dizin dolu; mevcut vault üzerine paket yazılamaz.')
    if destination.is_relative_to(PLUGIN):
        raise ValueError('Paket çıktı dizini kaynak ağacının dışında olmalıdır.')
    selection = json.loads((template / 'manifest.json').read_text(encoding='utf-8'))
    copies = {}
    for rel in selection['assets']:
        copies[rel] = template / 'assets' / rel
    for rel in engine_files:
        copies['.understory/scripts/' + rel] = SCRIPTS / rel
    for slug, config in selection['skills'].items():
        source = PLUGIN / config['source']
        for rel in config['files']:
            target = 'SKILL.md' if rel == config['entrypoint'] else rel
            copies[f'.agents/skills/{slug}/{target}'] = source / rel
    for rel, source in copies.items():
        if Path(rel).is_absolute() or '..' in Path(rel).parts or source.is_symlink() or not source.is_file():
            raise ValueError(f'Geçersiz veya eksik kaynak: {rel}')
    destination.mkdir(parents=True, exist_ok=True)
    for rel, source in sorted(copies.items()):
        target = destination / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    for rel in selection['directories']:
        (destination / rel).mkdir(parents=True, exist_ok=True)
    # The build manifest is also the source-snapshot identity; no Git repository is assumed.
    files = {rel: digest(destination / rel) for rel in sorted(copies)}
    source_id = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
    manifest = {'schema-version': 1, 'language': language, 'source_sha256': source_id,
                'files': files, 'engine_files': sorted(engine_files),
                'python_minimum': [3, 10], 'dependencies': ['PyYAML==6.0.3']}
    project = (PLUGIN / 'pyproject.toml').read_text(encoding='utf-8')
    floor = re.search(r'requires-python = ">=(\d+)\.(\d+)"', project)
    if not floor or tuple(map(int, floor.groups())) != tuple(manifest['python_minimum']):
        raise ValueError('Şablon Python sınırı kanonik motorla eşleşmiyor.')
    path = destination / '.understory/release.json'
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return manifest


def archive_release(directory, output):
    directory, output = Path(directory).resolve(), Path(output).resolve()
    manifest = json.loads((directory / '.understory/release.json').read_text(encoding='utf-8'))
    allowed = {*manifest['files'], '.understory/release.json'}
    paths = sorted(directory.rglob('*'))
    actual = {p.relative_to(directory).as_posix() for p in paths if p.is_file()}
    if actual != allowed or any(p.is_symlink() for p in paths):
        raise ValueError('Paket manifestosu dışında dosya veya bağlantı var; kullanıcı verisi arşivlenemez.')
    if any(digest(directory / rel) != value for rel, value in manifest['files'].items()):
        raise ValueError('Paket manifestosu ile dosya hash değerleri eşleşmiyor.')
    if output.is_relative_to(directory):
        raise ValueError('ZIP dosyası paket dizininin dışında olmalıdır.')
    if output.exists():
        raise ValueError('ZIP hedefi zaten var; yeni bir çıktı adı kullanın.')
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            archive.write(path, path.relative_to(directory).as_posix() + ('/' if path.is_dir() else ''))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--zip', type=Path)
    args = parser.parse_args()
    try:
        manifest = build_release(args.output)
        if args.zip:
            archive_release(args.output, args.zip)
        print(json.dumps({'ok': True, 'files': len(manifest['files']), 'source_sha256': manifest['source_sha256']}, ensure_ascii=False))
        return 0
    except (OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
