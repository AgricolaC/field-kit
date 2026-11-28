#!/usr/bin/env python3
"""applet_cli.py —— Read, backfill and grade Study Desk applet attempts (ADR-0047).

    applet_cli.py import FILE [FILE ...]        # backfill exported awa_*.json (idempotent)
    applet_cli.py list [--status ungraded] [--kind essay] [--full]
    applet_cli.py show ID
    applet_cli.py grade ID (--score 3.5 | --verdict partial) --notes "..." [--grader NAME] [--force]

All output is JSON. The store is .understory/applet_attempts.sqlite.
"""

from __future__ import annotations

import sys

if __name__ == "__main__":
    import modern_python
    modern_python.ensure(__file__)

import argparse
import json
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

import vault_root
from study import applet_store


def _vault(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    found = vault_root.from_env() or vault_root.find() or vault_root.global_default()
    if found is None:
        raise applet_store.AttemptError("No vault root detected. Pass --vault /path/to/vault")
    return Path(found)


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--vault", help="vault root (default: auto-detect)")
    p = argparse.ArgumentParser(prog="applet_cli.py", description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("import", parents=[common], help="store exported applet JSON files")
    s.add_argument("files", nargs="+")
    s.add_argument("--applet", default="gre-awa")
    s = sub.add_parser("list", parents=[common])
    s.add_argument("--status", choices=["ungraded", "graded"])
    s.add_argument("--kind", choices=list(applet_store.KINDS))
    s.add_argument("--limit", type=int, default=50)
    s.add_argument("--full", action="store_true", help="include answers, timing and raw payload")
    s = sub.add_parser("show", parents=[common])
    s.add_argument("id")
    s = sub.add_parser("grade", parents=[common])
    s.add_argument("id")
    s.add_argument("--score", type=float, help="essay score 0-6, half points")
    s.add_argument("--verdict", choices=list(applet_store.VERDICTS))
    s.add_argument("--notes", required=True)
    s.add_argument("--grader", default="")
    s.add_argument("--force", action="store_true", help="overwrite an existing grade")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        vault = _vault(args.vault)
        if args.cmd == "import":
            results = []
            for f in args.files:
                try:
                    payload = json.loads(Path(f).read_text(encoding="utf-8"))
                    results.append({"file": f, **applet_store.ingest(vault, payload, applet=args.applet,
                                                                     source=f"import:{Path(f).name}")})
                except (OSError, json.JSONDecodeError, applet_store.AttemptError) as exc:
                    results.append({"file": f, "error": str(exc)})
            out = {"ok": not any("error" in r for r in results), "results": results}
        elif args.cmd == "list":
            out = {"ok": True, "attempts": applet_store.list_attempts(
                vault, status=args.status, kind=args.kind, limit=args.limit, full=args.full)}
        elif args.cmd == "show":
            out = {"ok": True, "attempt": applet_store.get_attempt(vault, args.id)}
        else:
            out = {"ok": True, "attempt": applet_store.grade(
                vault, args.id, score=args.score, verdict=args.verdict, notes=args.notes,
                grader=args.grader, force=args.force)}
    except applet_store.AttemptError as exc:
        out = {"ok": False, "error": str(exc)}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
