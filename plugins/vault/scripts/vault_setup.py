#!/usr/bin/env python3
"""Türkçe vault: yerel ortam kurulumu, denetim ve devam edilebilir kişiselleştirme."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ.setdefault('PYTHONUTF8', '1')


def root_path(raw=None):
    root = Path(raw).resolve() if raw else Path(__file__).resolve().parents[2]
    manifest = root / '.understory/release.json'
    if not manifest.is_file() or manifest.is_symlink() or (root / '.understory').is_symlink():
        raise ValueError('Geçerli, bağımsız şablon bulunamadı. Orijinal ZIP dosyasını ayrı bir klasöre açın.')
    return root


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix='.setup-')
    try:
        with os.fdopen(handle, 'w', encoding='utf-8') as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def environment_python(root):
    folder = root / '.understory/runtime/venv'
    return folder / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def release(root):
    value = json.loads((root / '.understory/release.json').read_text(encoding='utf-8'))
    if value.get('schema-version') != 1:
        raise ValueError('Desteklenmeyen paket sürümü.')
    return value


def check(root):
    manifest = release(root)
    failures = []
    for rel in manifest['files']:
        target = root / rel
        if not target.is_file() or target.is_symlink():
            failures.append('Paket dosyası eksik veya bağlantı: ' + rel)
    for rel in manifest['engine_files']:
        target = root / '.understory/scripts' / rel
        if not target.is_file() or target.is_symlink() or hashlib.sha256(target.read_bytes()).hexdigest() != manifest['files']['.understory/scripts/' + rel]:
            failures.append('Motor dosyası eksik veya değişmiş: ' + rel)
    python = environment_python(root)
    receipt_path = root / '.understory/setup.json'
    receipt = json.loads(receipt_path.read_text(encoding='utf-8')) if receipt_path.exists() else {}
    if receipt.get('root') != str(root):
        failures.append('Kurulum tamamlanmamış veya vault taşınmış. Setup.cmd komutunu yeniden çalıştırın.')
    if not python.is_file():
        failures.append('Yerel Python ortamı eksik. Setup.cmd komutunu çalıştırın.')
    if not failures:
        # -B prevents import verification from changing even a cache file.
        modules = [rel[:-3].removesuffix('/__init__').replace('/', '.') for rel in manifest['engine_files'] if rel.endswith('.py')]
        code = 'import importlib,sys;sys.path.insert(0,sys.argv[1]);' + ';'.join(f'importlib.import_module({m!r})' for m in modules)
        result = subprocess.run([str(python), '-B', '-c', code, str(root / '.understory/scripts')],
                                capture_output=True, text=True, env=clean_env())
        if result.returncode:
            failures.append('Motor bağımlılıkları yüklenemedi: ' + result.stderr.strip().splitlines()[-1])
    return {'ok': not failures, 'message': 'Teknik kurulum doğrulandı.' if not failures else 'Kurulum henüz hazır değil.', 'errors': failures}


def clean_env():
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'PYTHONHOME')}
    env.update(PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
    return env


def install(root):
    manifest = release(root)
    if not (root / '.understory/setup.json').exists() and not (root / '.understory/onboarding.json').exists():
        existing = [p for p in root.rglob('*.md') if p.relative_to(root).as_posix() not in manifest['files']]
        if existing:
            raise ValueError('Mevcut notlar bulundu. Şablonu mevcut kasa üzerine kurmayın; ZIP dosyasını boş bir klasöre çıkarın.')
    if sys.version_info[:2] < tuple(manifest['python_minimum']):
        raise ValueError('Python 3.10 veya üzeri gerekli: https://www.python.org/downloads/windows/')
    runtime = root / '.understory/runtime'
    if runtime.is_symlink() or (runtime / 'venv').is_symlink():
        raise ValueError('Çalışma ortamı sembolik bağlantı olamaz.')
    python = environment_python(root)
    receipt_path = root / '.understory/setup.json'
    receipt = json.loads(receipt_path.read_text(encoding='utf-8')) if receipt_path.exists() else {}
    # A moved venv is disposable. Rebuild in place; never remove databases or notes.
    if not python.exists() or receipt.get('root') != str(root):
        import venv
        venv.EnvBuilder(with_pip=True, clear=True).create(runtime / 'venv')
    probe = subprocess.run([str(python), '-c', 'import yaml'], capture_output=True, env=clean_env())
    if probe.returncode:
        result = subprocess.run([str(python), '-m', 'pip', 'install', '--disable-pip-version-check', *manifest['dependencies']],
                                capture_output=True, text=True, env=clean_env())
        if result.returncode:
            raise ValueError('Bağımlılık kurulamadı. İnternet bağlantısını kontrol edip Setup.cmd komutunu tekrarlayın.\n' + result.stderr[-2000:])
    atomic_json(receipt_path, {'schema-version': 1, 'root': str(root), 'source_sha256': manifest['source_sha256'], 'technical_complete': False})
    result = check(root)
    if result['ok']:
        atomic_json(receipt_path, {'schema-version': 1, 'root': str(root), 'source_sha256': manifest['source_sha256'], 'technical_complete': True})
        result['message'] = 'Kurulum hazır. Klasörü Obsidian ve ajanınızda açın; “Bu kasayı benimle kur” yazın.'
    return result


def windows_name(value):
    if not isinstance(value, str) or not value.strip() or value != value.strip() or value.endswith(('.', ' ')):
        raise ValueError('first-pursuit.title: boş veya sonunda nokta/boşluk olan ad kullanılamaz.')
    if any(ord(c) < 32 for c in value) or re.search(r'[<>:"/\\|?*\[\]#]', value) or value in ('.', '..'):
        raise ValueError('first-pursuit.title: geçersiz dosya adı.')
    if re.fullmatch(r'(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?', value, re.I):
        raise ValueError('first-pursuit.title: Windows için ayrılmış dosya adı.')
    return value


def onboarding(root, answers):
    from operator_profile import PROFILE, load_profile, note_text, read_note, safe_path, validate_profile, write_text, scaffold_daily
    if not isinstance(answers, dict):
        raise ValueError('Yanıtlar bir JSON nesnesi olmalıdır.')
    accepted = {'name', 'habits', 'effort-enabled', 'review-cadence', 'first-pursuit', 'operator-rules', 'study-policy', 'schedule'}
    if answers.keys() - accepted:
        raise ValueError('Bilinmeyen yanıt alanları: ' + ', '.join(sorted(answers.keys() - accepted)))
    current = load_profile(root)
    profile = dict(current or {'schema-version': 1, 'name': '', 'language': 'tr', 'habits': [], 'effort-enabled': False,
                               'review-cadence': {'weekly': None, 'quarterly': False}})
    profile_path = safe_path(root, PROFILE)
    profile_body = read_note(profile_path)[1] if current else '# Kullanıcı Profili\n\nBu not kalıcı tercihlerinin tek kaynağıdır. Teknik anahtarları koruyarak düzenleyebilirsin.\n'
    for key in ('name', 'habits', 'effort-enabled', 'review-cadence'):
        if key not in answers:
            continue
        if current and profile.get(key) not in ('', [], None, False, {'weekly': None, 'quarterly': False}) and profile[key] != answers[key]:
            raise ValueError(f'{key}: mevcut tercih farklı; profil notunda açık bir değişiklik yapın. İçerik korundu.')
        profile[key] = answers[key]
    validate_profile(profile)
    writes = {PROFILE: note_text(profile, profile_body)}
    existing_state_path = safe_path(root, '.understory/onboarding.json')
    progress = json.loads(existing_state_path.read_text(encoding='utf-8')) if existing_state_path.exists() else {'schema-version': 1, 'generated': {}}
    generated = progress.get('generated', {})
    for key, rel, heading in [('operator-rules', '50_Personal/Me/Operator Manual.md', 'Kendi Kurallarım'),
                              ('study-policy', '90_Meta/Study Policy.md', 'Çalışma Politikası')]:
        if key in answers:
            if not isinstance(answers[key], str):
                raise ValueError(f'{key}: metin olmalıdır.')
            target = safe_path(root, rel)
            expected = generated.get(rel) or release(root)['files'].get(rel)
            if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != expected:
                raise ValueError(f'{rel}: düzenlenmiş not korundu; değişikliği doğrudan bu nota uygulayın.')
            writes[rel] = f'# {heading}\n\n{answers[key]}\n'
    atlas_path = safe_path(root, '00_Life_Atlas.md')
    atlas, atlas_body = read_note(atlas_path)
    if 'schedule' in answers:
        schedule = answers['schedule']
        if not isinstance(schedule, dict) or set(schedule) - {'day-kinds', 'weekday-kinds', 'commitments'}:
            raise ValueError('schedule: day-kinds, weekday-kinds, commitments alanları desteklenir.')
        kinds = schedule.get('day-kinds', {})
        weekdays = schedule.get('weekday-kinds', {})
        if not isinstance(kinds, dict) or not kinds or not isinstance(weekdays, dict) or set(weekdays) != {'mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'}:
            raise ValueError('schedule: gün türleri ve haftanın yedi günü birlikte tanımlanmalıdır.')
        for name, capacity in kinds.items():
            if not isinstance(name, str) or not isinstance(capacity, dict) or set(capacity) != {'deep', 'build', 'retrieval', 'maintenance'}:
                raise ValueError('schedule.day-kinds: dört kapasite alanı birlikte gereklidir.')
            if any(type(n) not in (int, float) or not 0 <= n < float('inf') for n in capacity.values()):
                raise ValueError('schedule.day-kinds: kapasiteler sonlu, negatif olmayan dakika değerleridir.')
        if any(k not in kinds for k in weekdays.values()) or not isinstance(schedule.get('commitments', []), list):
            raise ValueError('schedule.weekday-kinds: bütün günler mevcut bir türü kullanmalıdır.')
        if progress.get('schedule_set') and any(atlas.get(k) != v for k, v in schedule.items()):
            raise ValueError('schedule: mevcut takvim farklı; Yaşam Atlası içinde açık bir değişiklik yapın.')
        atlas.update(schedule)
    pursuit = answers.get('first-pursuit')
    pursuit_rel = progress.get('first_pursuit')
    if pursuit is not None:
        if not isinstance(pursuit, dict) or pursuit.get('kind') not in ('interest', 'pursuit'):
            raise ValueError('first-pursuit.kind: interest veya pursuit olmalıdır.')
        title = windows_name(pursuit.get('title'))
        objective = pursuit.get('objective', '')
        if not isinstance(objective, str):
            raise ValueError('first-pursuit.objective: metin olmalıdır.')
        pursuit_rel = f'60_Projects/Interests/{title}.md' if pursuit['kind'] == 'interest' else f'60_Projects/{title}/PURSUIT.md'
        if progress.get('first_pursuit') and pursuit_rel != progress['first_pursuit']:
            raise ValueError('İlk hedef zaten oluşturulmuş; yeni hedefi ayrı bir not olarak ekleyin.')
        header = {'type': pursuit['kind'], ('interest-id' if pursuit['kind'] == 'interest' else 'pursuit-id'): title,
                  'title': title, 'status': 'active', 'study-weight': 1, 'covers': []}
        if pursuit.get('target-date'):
            if pursuit['kind'] == 'interest':
                raise ValueError('Merak alanına son tarih eklemeyin; tarihli iş için pursuit seçin.')
            from datetime import date
            date.fromisoformat(pursuit['target-date'])
            header['target-date'] = pursuit['target-date']
        target = safe_path(root, pursuit_rel)
        if not target.exists():
            writes[pursuit_rel] = note_text(header, f'# {title}\n\n## Amaç\n{objective}\n\n## Kaynaklar\n\n## Açık Sorular\n\n## Kavramlar\n\n## Sonraki Adım\n')
        link = '[[' + pursuit_rel.removesuffix('.md') + '|' + title + ']]'
        if link not in atlas_body:
            if '<!-- ROSTER -->' not in atlas_body:
                raise ValueError('Yaşam Atlası hedef ekleme işareti bulunamadı; mevcut metin korundu.')
            atlas_body = atlas_body.replace('<!-- ROSTER -->', '- ' + link + '\n<!-- ROSTER -->')
    if pursuit is not None or 'schedule' in answers:
        writes['00_Life_Atlas.md'] = note_text(atlas, atlas_body)
    # Validate every write before touching any note. Each individual write is atomic;
    # resume reconciles notes left by an interrupted multi-file operation.
    for rel in writes:
        safe_path(root, rel)
    for rel, text in writes.items():
        path = safe_path(root, rel)
        if not path.exists() or path.read_text(encoding='utf-8') != text:
            write_text(path, text)
        generated[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    if pursuit_rel and not safe_path(root, pursuit_rel).exists():
        raise ValueError('İlk hedef dosyası bulunamadı.')
    progress.update(first_pursuit=pursuit_rel, generated=generated)
    if 'schedule' in answers:
        progress['schedule_set'] = True
    progress['complete'] = bool(profile['name'].strip() and pursuit_rel)
    atomic_json(existing_state_path, progress)
    daily = scaffold_daily(root) if progress['complete'] else None
    return {'ok': True, 'message': 'Tercihler kaydedildi.' if progress['complete'] else 'Görüşme kaydedildi; eksik sorularla devam edebilirsiniz.',
            'onboarding_complete': progress['complete'], 'first_pursuit': pursuit_rel, 'daily': daily}


def status(root):
    path = root / '.understory/onboarding.json'
    progress = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    return {'ok': True, 'onboarding_complete': bool(progress.get('complete')),
            'technical': check(root), 'message': 'Kurulum ve görüşme ayrı aşamalardır.'}


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['install', 'check', 'onboard', 'status'])
    parser.add_argument('--vault')
    parser.add_argument('--answers', help='JSON dosyası; standart girdi için -')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    try:
        root = root_path(args.vault)
        if args.command == 'onboard':
            if not args.answers:
                raise ValueError('Görüşme yanıtlarını --answers ile verin; ajana “Bu kasayı benimle kur” yazabilirsiniz.')
            answers = json.load(sys.stdin) if args.answers == '-' else json.loads(Path(args.answers).read_text(encoding='utf-8'))
            result = onboarding(root, answers)
        else:
            result = {'install': install, 'check': check, 'status': status}[args.command](root)
    except (OSError, ValueError, ImportError, subprocess.SubprocessError) as error:
        result = {'ok': False, 'message': 'İşlem tamamlanamadı.', 'errors': [str(error)]}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result['message'])
        for error in result.get('errors', []):
            print('- ' + error)
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
