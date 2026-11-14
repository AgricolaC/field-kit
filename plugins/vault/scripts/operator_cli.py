#!/usr/bin/env python3
"""Türkçe çalışma ve yaşam komutları; makine verileri teknik JSON olarak kalır."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

from operator_profile import (as_day, habit_report, load_profile, note_text, safe_path,
                              scaffold_daily, sync_habits, update_daily, write_text)


def review_note(vault, mode, day=None):
    day = as_day(day)
    profile = load_profile(vault)
    if profile is None:
        raise ValueError('Önce kurulum görüşmesini tamamlayın.')
    if mode == 'weekly':
        year, week, _ = day.isocalendar()
        name = f'{year}-W{week:02d}'
        title = 'Haftalık Değerlendirme'
        questions = ['Somut olarak ne ürettim?', 'Hangi hedef hâlâ anlamlı, hangisini bırakmalıyım?',
                     'Planlanan kapasite ile kanıtlı gerçekleşen süreler nerede ayrıştı?',
                     'Önümüzdeki haftanın sabit yükümlülükleri neler?', 'Gelecek haftanın tek önceliği ne?']
    else:
        name = f'{day.year}-Q{(day.month-1)//3+1}'
        title = 'Üç Aylık Değerlendirme'
        questions = ['Hangi hedefler hayatımda karşılık buluyor?', 'Neyi sürdürmek, durdurmak veya başlatmak istiyorum?',
                     'Kendi kurallarımla davranışlarım nerede ayrıştı?', 'İlişkilerime, sağlığıma ve dinlenmeme nasıl yer açtım?',
                     'Gelecek üç ayda neyi üreteceğim; bunu hangi gözlemle anlayacağım?']
    path = safe_path(vault, f'40_Journal/{name}.md')
    if not path.exists():
        body = f'# {title} — {name}\n\nKullanıcı: {profile.get("name", "")}\n\n'
        body += '\n\n'.join(f'## {i}. {q}\n\n' for i, q in enumerate(questions, 1))
        body += '\n\nGözlemleri günlük notlarına ve hedeflere bağla. Henüz bildirilmemiş veriyi başarısızlık sayma.\n'
        write_text(path, note_text({'type': mode, 'date': day.isoformat()}, body))
    return {'ok': True, 'message': f'{title} hazır; mevcut içerik korundu.', 'path': str(path)}


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    argv = list(sys.argv[1:] if argv is None else argv)
    vault = Path(__file__).resolve().parents[2]
    if argv and argv[0] in ('study', 'retrieve', 'doctor', 'health'):
        command, *rest = argv
        scripts = Path(__file__).resolve().parent
        if command == 'study':
            target, prefix = 'study_cli.py', rest or ['plan']
        elif command == 'health':
            target, prefix = 'lint.py', rest
        else:
            target, prefix = 'understory_cli.py', [command, *rest]
        return subprocess.call([sys.executable, str(scripts / target), *prefix, '--vault', str(vault)], cwd=vault)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['today', 'pulse', 'debrief', 'weekly', 'quarterly', 'habits'])
    parser.add_argument('--date', help='YYYY-MM-DD')
    parser.add_argument('--completed', default='')
    parser.add_argument('--learnings', default='')
    parser.add_argument('--energy', default='')
    parser.add_argument('--next', default='')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    try:
        if args.command == 'today':
            result = scaffold_daily(vault, args.date)
        elif args.command in ('pulse', 'debrief'):
            result = update_daily(vault, args.date, mode=args.command, completed=args.completed,
                                  learnings=args.learnings, energy_check=args.energy,
                                  afternoon_mode=args.next, tomorrow_goal=args.next)
        elif args.command == 'habits':
            sync_habits(vault)
            result = habit_report(vault)
        else:
            result = review_note(vault, args.command, args.date)
        result.setdefault('ok', True)
    except (OSError, ValueError) as error:
        result = {'ok': False, 'message': str(error)}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result.get('message') or '\n'.join(result.get('lines', [])) or 'Alışkanlık gözlemleri hazır.')
        if 'path' in result:
            print(result['path'])
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
