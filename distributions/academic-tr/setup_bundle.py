#!/usr/bin/env python3
"""Ortak paket: yerel field-kit dosyalarını ve kasa ortamını hazırla."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import subprocess
import sys
sys.dont_write_bytecode = True
from install import install, verify_payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    vault = root / 'Obsidian-Vault-TR'
    try:
        verify_payload()
        # Reject file conflicts before bootstrapping an environment. Restore missing
        # preprojected skills before the vault verifies its complete release manifest.
        field_kit = install(vault, check=args.check)
        action = 'check' if args.check else 'install'
        result = subprocess.run([sys.executable, '-B', str(vault / '.understory/scripts/vault_setup.py'),
                                 action, '--vault', str(vault), '--json'], capture_output=True, encoding='utf-8')
        if result.returncode:
            try:
                detail = json.loads(result.stdout)
            except ValueError:
                detail = {'errors': [result.stderr.strip() or result.stdout.strip()]}
            value = {'ok': False, 'stage': 'vault', 'vault': detail,
                     'message': 'Kasa kurulumu tamamlanmadı. Ayrıntıyı kontrol edip Setup.cmd dosyasını yeniden çalıştırın.'}
        else:
            value = {'ok': field_kit['ok'], 'vault': json.loads(result.stdout), 'field_kit': field_kit,
                     'message': 'Ortak paket hazır. Obsidian ve ajanınızda Obsidian-Vault-TR klasörünü açın; “Bu kasayı benimle kur” yazın.'}
            if not field_kit['ok']:
                value['message'] = 'Field-kit denetimi tamamlanmadı; ayrıntıyı kontrol edin.'
    except (OSError, ValueError, TypeError) as error:
        value = {'ok': False, 'errors': [str(error)], 'message': 'Kurulum durdu.'}
    if args.json:
        print(json.dumps(value, ensure_ascii=False))
    else:
        print(value['message'])
        if not value['ok']:
            print(json.dumps(value, ensure_ascii=False, indent=2))
    return 0 if value['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
