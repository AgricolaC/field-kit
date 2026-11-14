#!/usr/bin/env python3
"""Build one Turkish academic vault + field-kit archive from explicit source selections."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import zipfile

BASE = Path(__file__).resolve().parent
REPO = BASE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(REPO / 'plugins/vault/scripts'))
from template_builder import build_release as build_vault
from install import digest, relative, safe_path


def json_bytes(data):
    return (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def identity(files):
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


def write_json(path, data):
    path.write_bytes(json_bytes(data))


def source_file(root, rel):
    path = safe_path(root, rel)
    if not path.is_file():
        raise ValueError('Kaynak dosya eksik: ' + rel)
    return path


def build_release(destination):
    raw = Path(destination).absolute()
    if raw.is_symlink():
        raise ValueError('Çıktı dizini bağlantı olamaz.')
    destination = raw.resolve()
    if destination.is_relative_to(REPO):
        raise ValueError('Çıktı dizini field-kit kaynak ağacının dışında olmalı.')
    if destination.exists() and (not destination.is_dir() or any(destination.iterdir())):
        raise ValueError('Hedef dolu; yeni ve boş bir çıktı dizini kullanın.')
    selection = json.loads((BASE / 'selection.json').read_text(encoding='utf-8'))
    copies = {'install.py': source_file(BASE, 'install.py'),
              'setup_bundle.py': source_file(BASE, 'setup_bundle.py'),
              'selection.json': source_file(BASE, 'selection.json'),
              'LICENSE': source_file(REPO, 'LICENSE'), 'NOTICE': source_file(REPO, 'NOTICE')}
    projection = {}
    sources = {}
    for slug, config in selection['skills'].items():
        if not slug or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in slug):
            raise ValueError('Geçersiz beceri adı: ' + slug)
        sources[slug] = {'plugin': config['plugin'], 'adaptation': 'Turkish humanities adaptation',
                         'sources': {name: digest(source_file(REPO, name)) for name in config['sources']}}
        for name in config['files']:
            rel = f'skills/{slug}/{relative(name)}'
            copies[rel] = source_file(BASE, rel)
            projection[f'.agents/skills/{slug}/{name}'] = rel
    for target, source in selection['notes'].items():
        relative(target)
        copies[source] = source_file(BASE, source)
        projection[target] = source
    for name in selection['companion_assets']:
        copies[name] = source_file(BASE / 'assets', name)
    root_copies = {name: source_file(BASE / 'assets', name) for name in selection['root_assets']}
    # Validate all selected paths before materializing a destination.
    for name in [*copies, *root_copies, *projection]:
        relative(name)
    destination.mkdir(parents=True, exist_ok=True)
    vault = destination / 'Obsidian-Vault-TR'
    build_vault(vault)
    companion = destination / 'Field-Kit'
    companion.mkdir()
    for name, source in copies.items():
        path = companion / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, path)
    write_json(companion / 'sources.json', {'schema-version': 1, 'skills': sources})
    for name, source in root_copies.items():
        shutil.copyfile(source, destination / name)
    files = {p.relative_to(companion).as_posix(): digest(p) for p in sorted(companion.rglob('*')) if p.is_file()}
    manifest = {'schema-version': 1, 'language': 'tr', 'files': files, 'source_sha256': identity(files),
                'projection': projection, 'plugins': ['core', 'research', 'craft']}
    write_json(companion / 'release.json', manifest)
    # Preproject the skills so the vault's first technical setup accepts the known files.
    vault_manifest = json.loads((vault / '.understory/release.json').read_text(encoding='utf-8'))
    for target, source in projection.items():
        path = safe_path(vault, target)
        if path.exists():
            raise ValueError('Kasa dağıtımıyla beceri çakışması: ' + target)
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(companion / source, path)
        vault_manifest['files'][target] = digest(path)
    vault_manifest['source_sha256'] = identity(vault_manifest['files'])
    vault_manifest['field_kit_source_sha256'] = manifest['source_sha256']
    write_json(vault / '.understory/release.json', vault_manifest)
    bundle_files = {p.relative_to(destination).as_posix(): digest(p)
                    for p in sorted(destination.rglob('*')) if p.is_file()}
    bundle = {'schema-version': 1, 'language': 'tr', 'edition': 'academic-humanities',
              'files': bundle_files, 'source_sha256': identity(bundle_files),
              'skills': {'vault': 7, 'field-kit': len(selection['skills'])}}
    write_json(destination / 'bundle-release.json', bundle)
    return bundle


def archive_release(directory, output):
    directory = Path(directory).resolve()
    output = Path(output).absolute()
    if output.exists() or output.is_symlink():
        raise ValueError('ZIP hedefi zaten var; yeni bir çıktı adı kullanın.')
    if output.resolve().is_relative_to(directory):
        raise ValueError('ZIP dosyası paket dizininin dışında olmalı.')
    manifest = json.loads(source_file(directory, 'bundle-release.json').read_text(encoding='utf-8'))
    expected = manifest['files']
    if manifest['source_sha256'] != identity(expected):
        raise ValueError('Paket kimliği eşleşmiyor.')
    paths = sorted(directory.rglob('*'))
    for path in paths:
        safe_path(directory, path.relative_to(directory).as_posix())
    actual = {p.relative_to(directory).as_posix() for p in paths if p.is_file()}
    if actual != set(expected) | {'bundle-release.json'}:
        raise ValueError('Manifesto dışında dosya var; kullanıcı verisi paketlenemez.')
    for name, value in expected.items():
        if digest(source_file(directory, name)) != value:
            raise ValueError('Dosya hash değeri eşleşmiyor: ' + name)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            name = path.relative_to(directory).as_posix()
            archive.write(path, name + ('/' if path.is_dir() else ''))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--zip', type=Path)
    args = parser.parse_args()
    try:
        result = build_release(args.output)
        if args.zip:
            archive_release(args.output, args.zip)
        print(json.dumps({'ok': True, 'files': len(result['files']), 'skills': result['skills']}, ensure_ascii=False))
        return 0
    except (OSError, ValueError, TypeError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
