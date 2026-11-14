"""Portable operator choices, Turkish daily notes, and nullable habit observations."""
from __future__ import annotations

import hashlib
import os
import re
import sqlite3
import tempfile
from contextlib import closing
from datetime import date, datetime
from pathlib import Path

import yaml

PROFILE = '90_Meta/Operator Profile.md'
EFFORT = {
    'vitality': 'Bedensel bakım', 'intellectual-depth': 'Düşünsel derinlik',
    'strategic-agency': 'Amaçlı eylem', 'character-integrity': 'Tutarlılık',
    'relational-presence': 'İlişkilere dikkat', 'attentional-slack': 'Dinlenme payı',
}
WEEKDAYS_TR = ('pazartesi', 'salı', 'çarşamba', 'perşembe', 'cuma', 'cumartesi', 'pazar')


def safe_path(vault, relative):
    root = Path(vault).resolve()
    path = root / relative
    if not path.resolve().is_relative_to(root):
        raise ValueError('Dosya yolu vault dışında olamaz.')
    for parent in [path, *path.parents]:
        if parent == root:
            break
        if parent.is_symlink():
            raise ValueError('Yazma yolunda sembolik bağlantı kullanılamaz.')
    return path


def write_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix='.' + path.name)
    try:
        with os.fdopen(handle, 'w', encoding='utf-8', newline='\n') as stream:
            stream.write(text)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def read_note(path):
    text = Path(path).read_text(encoding='utf-8-sig')
    match = re.match(r'\A---\r?\n(.*?)\r?\n---(?:\r?\n|$)', text, re.S)
    if not match:
        raise ValueError(f'YAML başlığı bulunamadı: {Path(path).name}')
    try:
        data = yaml.safe_load(match.group(1)) or {}
    except yaml.YAMLError as error:
        raise ValueError(f'Geçersiz YAML başlığı: {Path(path).name}. Mevcut dosya korundu.') from error
    if not isinstance(data, dict):
        raise ValueError('YAML başlığı bir alan eşlemesi olmalıdır.')
    return data, text[match.end():]


def note_text(data, body):
    return '---\n' + yaml.safe_dump(data, allow_unicode=True, sort_keys=False) + '---\n\n' + body.lstrip()


def validate_profile(data):
    if not isinstance(data, dict) or type(data.get('schema-version')) is not int or data['schema-version'] != 1:
        raise ValueError('schema-version: desteklenen sürüm 1 olmalıdır.')
    if data.get('language') != 'tr':
        raise ValueError('language: bu paket Türkçe (tr) kullanır.')
    if not isinstance(data.get('name', ''), str):
        raise ValueError('name: metin olmalıdır.')
    if type(data.get('effort-enabled', False)) is not bool:
        raise ValueError('effort-enabled: true veya false olmalıdır.')
    habits = data.get('habits', [])
    if not isinstance(habits, list):
        raise ValueError('habits: liste olmalıdır.')
    seen = set()
    for habit in habits:
        if not isinstance(habit, dict):
            raise ValueError('habits: her alışkanlığın id ve label alanları olmalıdır.')
        key, label = habit.get('id', ''), habit.get('label', '')
        if not isinstance(key, str) or not re.fullmatch(r'[a-z][a-z0-9-]*', key) or key in seen:
            raise ValueError('habits.id: benzersiz, küçük ASCII harfli bir kimlik gereklidir.')
        if not isinstance(label, str) or not label.strip() or '\n' in label:
            raise ValueError('habits.label: tek satırlık bir açıklama gereklidir.')
        seen.add(key)
    cadence = data.get('review-cadence', {})
    if not isinstance(cadence, dict) or cadence.get('weekly') not in (None, *WEEKDAYS_TR):
        raise ValueError('review-cadence.weekly: Türkçe gün adı veya null gereklidir.')
    if type(cadence.get('quarterly', False)) is not bool:
        raise ValueError('review-cadence.quarterly: true veya false olmalıdır.')
    return data


def load_profile(vault):
    path = safe_path(vault, PROFILE)
    return validate_profile(read_note(path)[0]) if path.exists() else None


def as_day(value=None):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(value) if value else date.today()


def scaffold_daily(vault, day=None, **values):
    day = as_day(day)
    profile = load_profile(vault)
    if profile is None:
        raise ValueError('Önce kullanıcı profilini oluşturun.')
    path = safe_path(vault, f'40_Journal/{day.isoformat()}.md')
    if path.exists():
        return {'path': str(path), 'date': day.isoformat(), 'created': False,
                'status': 'existing', 'lines': ['Günlük zaten var; içeriği korundu.']}
    data = {'type': 'daily-cockpit', 'date': day.isoformat(), 'status': 'active',
            'study-budget': None, 'study-output': None,
            'biometrics': {'wake-time': values.get('wake_time'), 'sleep-time': values.get('sleep_time'),
                           'sleep-duration-hours': values.get('sleep_duration_hours'),
                           'sleep-quality': values.get('sleep_quality')},
            'habits': {h['id']: None for h in profile.get('habits', [])}, 'pursuit-sprints': {}}
    if profile.get('effort-enabled'):
        data['effort-telemetry'] = {k: {'score': None, 'proof': ''} for k in EFFORT}
    atlas = safe_path(vault, '00_Life_Atlas.md')
    roster = []
    if atlas.exists():
        body = atlas.read_text(encoding='utf-8').split('## I.', 1)[-1].split('\n## ', 1)[0]
        roster = list(dict.fromkeys(re.findall(r'\[\[[^\]\n]+\]\]', body)))
    habit_lines = [f'- **{h["label"]}** (`{h["id"]}`): henüz bildirilmedi.' for h in profile.get('habits', [])]
    import horizon
    upcoming = horizon.scan_horizon(Path(vault), days=14, reference_date=day)
    deadlines = [f'- {d["target_date"]}: [[{d["rel_path"]}|{d["title"]}]]' for d in upcoming.get('deadlines', [])]
    deadlines += [f'- {m["date"]}: {m["event"]} — [[{m["rel_path"]}]]' for m in upcoming.get('milestones', [])]
    lines = [f'# Günlük — {day.isoformat()}', f'\nKullanıcı: {profile.get("name") or "Henüz belirtilmedi"}',
             '\n## 1. Sabah', '- Bugünkü çalışma çıktısı: ' + (values.get('midday_target') or ''),
             '- Enerji ve koşullar: ', '- Beslenme planı: ' + (values.get('nutrition_plan') or ''),
             '- Bulunacağım yer: ' + (values.get('transit_whereabouts') or ''),
             '\n### Yaklaşan tarihler', *(deadlines or ['Henüz tarihli bir hedef yok.']),
             '\n### Etkin hedefler', *(['- ' + link for link in roster] or ['İlk hedefini veya merak alanını kurulum görüşmesinde seç.']),
             '\n### Seçtiğim alışkanlıklar', *(habit_lines or ['Henüz alışkanlık seçilmedi.']),
             '\n## 2. Gün Ortası', '- Tamamlananlar: ', '- Enerji ve kalan kapasite: ',
             '\n## 3. Günün Anlatısı', '\n## 4. Emek Değerlendirmesi',
             'Puanlama isteğe bağlıdır; sonuçları değil, örneklerle gösterilen çabayı değerlendir.' if profile.get('effort-enabled') else 'Emek puanlaması kapalı.',
             '\n## 5. Somut Çıktı', '\n## 6. Hızlı Notlar', '\n## 7. Akşam',
             '- Tamamlananlar: ', '- Öğrenilenler ve engeller: ', '- Yarın için tek odak: ',
             '\nAlışkanlık değerleri: `null` bilinmiyor, `false` yapılmadı, `true` yapıldı.\n']
    write_text(path, note_text(data, '\n'.join(lines)))
    return {'path': str(path), 'date': day.isoformat(), 'created': True, 'status': 'active',
            'lines': [f'Günlük oluşturuldu: 40_Journal/{day.isoformat()}.md']}


def update_daily(vault, day=None, *, mode, completed='', learnings='', recall_text=None,
                 scores=None, proofs=None, tomorrow_goal=None, auto_sync=True, **values):
    day = as_day(day)
    profile = load_profile(vault)
    if profile is None:
        raise ValueError('Kullanıcı profili bulunamadı.')
    path = safe_path(vault, f'40_Journal/{day.isoformat()}.md')
    data, body = read_note(path)
    if mode == 'pulse':
        heading = '## 2. Gün Ortası'
        replacement = f'{heading}\n- Tamamlananlar: {completed}\n- Enerji: {values.get("energy_check", "")}\n- Sonraki odak: {values.get("afternoon_mode", "")}\n'
    else:
        heading = '## 7. Akşam'
        data['status'] = 'frozen'
        if scores and not profile.get('effort-enabled'):
            raise ValueError('Emek puanlaması profilde kapalı.')
        for key in set(scores or {}) | set(proofs or {}):
            score = (scores or {}).get(key)
            proof = (proofs or {}).get(key, '')
            if key not in EFFORT or (score is not None and (type(score) is not int or not 1 <= score <= 10)):
                raise ValueError('effort-telemetry: puan 1–10 arasında bir tam sayı olmalıdır.')
            if score is not None and not proof.strip():
                raise ValueError('effort-telemetry.proof: her puan için somut bir örnek gereklidir.')
            data.setdefault('effort-telemetry', {}).setdefault(key, {}).update(score=score, proof=proof)
        replacement = f'{heading}\n- Tamamlananlar: {completed}\n- Öğrenilenler ve engeller: {learnings}\n- Yarın için tek odak: {tomorrow_goal or ""}\n'
        if recall_text:
            body = re.sub(r'## 3\. Günün Anlatısı\n.*?(?=\n## |\Z)', lambda _: '## 3. Günün Anlatısı\n' + recall_text + '\n', body, flags=re.S)
    pattern = re.escape(heading) + r'\n.*?(?=\n## |\Z)'
    if heading not in body:
        raise ValueError('Günlük bölümü bulunamadı; mevcut metin korunuyor.')
    body = re.sub(pattern, lambda _: replacement, body, flags=re.S)
    write_text(path, note_text(data, body))
    synced = sync_habits(vault) if auto_sync else None
    return {'path': str(path), 'date': day.isoformat(), 'status': data['status'],
            'sync_result': synced, 'lines': ['Gün ortası kaydedildi.' if mode == 'pulse' else 'Akşam değerlendirmesi kaydedildi.']}


def sync_habits(vault):
    """Unknown is SQL NULL. Fingerprints skip unchanged files; notes are never modified."""
    path = safe_path(vault, '.understory/telemetry.sqlite')
    path.parent.mkdir(parents=True, exist_ok=True)
    updated = skipped = 0
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.executescript('''
            CREATE TABLE IF NOT EXISTS habit_sources (source_path TEXT PRIMARY KEY, hash TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS habit_observations (
                day TEXT NOT NULL, habit_id TEXT NOT NULL,
                value INTEGER CHECK(value IN (0,1) OR value IS NULL), source_path TEXT NOT NULL,
                PRIMARY KEY(day, habit_id));
            CREATE TABLE IF NOT EXISTS effort_observations (
                day TEXT NOT NULL, dimension TEXT NOT NULL, score INTEGER NOT NULL CHECK(score BETWEEN 1 AND 10),
                proof TEXT NOT NULL, source_path TEXT NOT NULL, PRIMARY KEY(day, dimension));
        ''')
        for note in sorted((Path(vault) / '40_Journal').glob('????-??-??.md')):
            if note.is_symlink():
                continue
            day = as_day(note.stem).isoformat()
            source = note.relative_to(vault).as_posix()
            digest = hashlib.sha256(note.read_bytes()).hexdigest()
            old = conn.execute('SELECT hash FROM habit_sources WHERE source_path=?', (source,)).fetchone()
            if old and old[0] == digest:
                skipped += 1
                continue
            data, _ = read_note(note)
            observations = data.get('habits') or {}
            if not isinstance(observations, dict) or any(v is not None and type(v) is not bool for v in observations.values()):
                raise ValueError(f'habits: {source} içinde yalnızca true, false veya null kullanın.')
            if any(not isinstance(k, str) or not re.fullmatch(r'[a-z][a-z0-9-]*', k) for k in observations):
                raise ValueError(f'habits: {source} içinde geçersiz kimlik.')
            efforts = data.get('effort-telemetry') or {}
            if not isinstance(efforts, dict):
                raise ValueError(f'effort-telemetry: {source} içinde alan eşlemesi gereklidir.')
            effort_rows = []
            for dimension, observation in efforts.items():
                if dimension not in EFFORT or not isinstance(observation, dict):
                    raise ValueError(f'effort-telemetry: {source} içinde geçersiz boyut.')
                score, proof = observation.get('score'), observation.get('proof', '')
                if score is None:
                    continue
                if type(score) is not int or not 1 <= score <= 10 or not isinstance(proof, str) or not proof.strip():
                    raise ValueError(f'effort-telemetry: {source} içinde 1–10 puanı ve somut örnek gereklidir.')
                effort_rows.append((day, dimension, score, proof, source))
            conn.execute('DELETE FROM habit_observations WHERE source_path=?', (source,))
            conn.executemany('INSERT INTO habit_observations VALUES (?,?,?,?)',
                             [(day, k, None if v is None else int(v), source) for k, v in observations.items()])
            conn.execute('DELETE FROM effort_observations WHERE source_path=?', (source,))
            conn.executemany('INSERT INTO effort_observations VALUES (?,?,?,?,?)', effort_rows)
            conn.execute('INSERT OR REPLACE INTO habit_sources VALUES (?,?)', (source, digest))
            updated += 1
    return {'updated': updated, 'skipped': skipped}


def habit_report(vault):
    profile = load_profile(vault)
    path = safe_path(vault, '.understory/telemetry.sqlite')
    report = {'habits': {h['id']: {'label': h['label'], 'observed': 0, 'done': 0, 'rate': None}
                         for h in (profile or {}).get('habits', [])}, 'effort': {}}
    if path.exists():
        with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as conn:
            if conn.execute("SELECT 1 FROM sqlite_master WHERE name='habit_observations'").fetchone():
                for key, count, done, rate in conn.execute('SELECT habit_id, COUNT(value), COALESCE(SUM(value),0), AVG(value) FROM habit_observations GROUP BY habit_id'):
                    report['habits'].setdefault(key, {'label': key}).update(observed=count, done=done, rate=rate)
            if conn.execute("SELECT 1 FROM sqlite_master WHERE name='effort_observations'").fetchone():
                for dimension, count, mean in conn.execute('SELECT dimension, COUNT(score), AVG(score) FROM effort_observations GROUP BY dimension'):
                    report['effort'][dimension] = {'label': EFFORT.get(dimension, dimension), 'observed': count, 'mean': mean}
    return report
