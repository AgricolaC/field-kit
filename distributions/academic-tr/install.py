#!/usr/bin/env python3
"""Türkçe akademik field-kit seçkisini yalnızca belirtilen kasaya kur veya denetle."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile

BASE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def relative(value):
    if not isinstance(value, str) or not value or '\\' in value or ':' in value:
        raise ValueError('Geçersiz manifesto yolu.')
    path = PurePosixPath(value)
    if path.is_absolute() or path.as_posix() != value or any(p in ('.', '..') for p in path.parts):
        raise ValueError('Geçersiz manifesto yolu: ' + value)
    for part in path.parts:
        if re.search(r'[<>"|?*\x00-\x1f]', part) or part.endswith(('.', ' ')):
            raise ValueError('Windows için geçersiz yol: ' + value)
        if re.fullmatch(r'CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]', part.split('.')[0], re.I):
            raise ValueError('Windows için ayrılmış yol: ' + value)
    return path


def safe_path(root, value):
    path = root.joinpath(*relative(value).parts)
    current = root
    if root.is_symlink():
        raise ValueError('Kök dizin sembolik bağlantı olamaz.')
    for part in relative(value).parts:
        current = current / part
        attributes = getattr(current.lstat(), 'st_file_attributes', 0) if current.exists() else 0
        if current.is_symlink() or attributes & 0x400 or (hasattr(current, 'is_junction') and current.is_junction()):
            raise ValueError('Dosya yolu bağlantı olamaz: ' + value)
        if current != path and current.exists() and not current.is_dir():
            raise ValueError('Üst dizinle dosya çakışması: ' + value)
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('Dosya yolu kasa dışına çıkamaz: ' + value)
    return path


def verify_payload():
    path = safe_path(BASE, 'release.json')
    data = json.loads(path.read_text(encoding='utf-8'))
    if data.get('schema-version') != 1 or not isinstance(data.get('files'), dict) or not data['files']:
        raise ValueError('Desteklenmeyen field-kit manifestosu.')
    for name, expected in data['files'].items():
        source = safe_path(BASE, name)
        if not isinstance(expected, str) or not re.fullmatch(r'[a-f0-9]{64}', expected):
            raise ValueError('Geçersiz dosya hash değeri.')
        if not source.is_file() or digest(source) != expected:
            raise ValueError('Field-kit kaynağı eksik veya değişmiş: ' + name)
    identity = hashlib.sha256(json.dumps(data['files'], sort_keys=True).encode()).hexdigest()
    if data.get('source_sha256') != identity:
        raise ValueError('Field-kit kaynak kimliği eşleşmiyor.')
    if not isinstance(data.get('projection'), dict) or not data['projection']:
        raise ValueError('Beceri eşlemesi eksik.')
    for target, source in data['projection'].items():
        relative(target)
        if source not in data['files']:
            raise ValueError('Eşleme kaynağı manifestoda yok: ' + source)
        if not (target.startswith('.agents/skills/') or target.startswith('90_Meta/')):
            raise ValueError('Beklenmeyen kurulum hedefi: ' + target)
    selection = json.loads(safe_path(BASE, 'selection.json').read_text(encoding='utf-8'))
    projection = dict(selection['notes'])
    for slug, config in selection['skills'].items():
        for name in config['files']:
            projection[f'.agents/skills/{slug}/{name}'] = f'skills/{slug}/{name}'
    if projection != data['projection']:
        raise ValueError('Kurulum eşlemesi kaynak seçkisiyle eşleşmiyor.')
    return data


def atomic_bytes(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix='.field-kit-')
    try:
        with os.fdopen(handle, 'wb') as stream:
            stream.write(content)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def install(vault, check=False):
    data = verify_payload()
    raw = Path(vault).absolute()
    if raw.is_symlink() or (hasattr(raw, 'is_junction') and raw.is_junction()):
        raise ValueError('Kasa kökü bağlantı olamaz.')
    root = raw.resolve()
    release_path = safe_path(root, '.understory/release.json')
    rules = safe_path(root, '.understory/AGENTS.md')
    if not release_path.is_file() or not rules.is_file():
        raise ValueError('Uyumlu kasa bulunamadı. Önce Obsidian paketinin Setup.cmd dosyasını çalıştırın.')
    release = json.loads(release_path.read_text(encoding='utf-8'))
    if release.get('schema-version') != 1 or not isinstance(release.get('files'), dict):
        raise ValueError('Kasa manifestosu geçersiz.')
    marker = release.get('field_kit_source_sha256')
    if marker != data['source_sha256'] and not safe_path(root, '.understory/setup.json').is_file():
        raise ValueError('Önce bu kasanın Setup.cmd dosyasıyla teknik kurulumu tamamlayın.')
    receipt_path = safe_path(root, '.understory/field-kit.json')
    additions = []
    missing = []
    conflicts = []
    installed = {}
    # Preflight the complete write set before creating any directory or receipt.
    for name, source_rel in data['projection'].items():
        target = safe_path(root, name)
        expected = data['files'][source_rel]
        if name.startswith('.agents/skills/'):
            installed[name] = expected
            if target.exists() and (not target.is_file() or digest(target) != expected):
                conflicts.append(name)
        elif target.exists() and not target.is_file():
            conflicts.append(name)
        if not target.exists():
            missing.append(name)
            additions.append((target, safe_path(BASE, source_rel)))
    if conflicts:
        raise ValueError('Mevcut dosyayla çakışma; dosyalar korunuyor: ' + ', '.join(conflicts))
    receipt = {'schema-version': 1, 'source_sha256': data['source_sha256'], 'skills': installed}
    prior = json.loads(receipt_path.read_text(encoding='utf-8')) if receipt_path.exists() else None
    if check:
        errors = ['Dosya eksik: ' + name for name in missing]
        if prior != receipt:
            errors.append('Field-kit kurulum kaydı eksik veya sürümü farklı. Ortak Setup.cmd dosyasını çalıştırın.')
        return {'ok': not errors, 'errors': errors, 'skills': len({Path(p).parts[2] for p in installed}),
                'message': 'Field-kit dosyaları doğrulandı.' if not errors else 'Field-kit kurulumu eksik.'}
    for target, source in additions:
        atomic_bytes(target, source.read_bytes())
    if prior != receipt:
        atomic_bytes(receipt_path, (json.dumps(receipt, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    return {'ok': True, 'skills': len({Path(p).parts[2] for p in installed}), 'files_added': len(additions),
            'message': 'Akademik field-kit hazır. Kasayı ajanınızda açıp “Akademik çalışma düzenimi kur” yazın.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vault', type=Path, default=BASE.parent / 'Obsidian-Vault-TR')
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    try:
        result = install(args.vault, check=args.check)
    except (OSError, ValueError, TypeError) as error:
        result = {'ok': False, 'errors': [str(error)], 'message': 'Kurulum durdu; ayrıntıyı kontrol edin.'}
    print(json.dumps(result, ensure_ascii=False) if args.json else result['message'] + '\n' + '\n'.join(result.get('errors', [])))
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
