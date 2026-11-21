#!/usr/bin/env python3
"""Understory diagnostics, local snapshots and isolated restore verification."""

import argparse
import json
import datetime as dt
import sqlite3
import sys
from dataclasses import asdict
from pathlib import Path

import telemetry_port
import vault_root
from understory_maintenance import create_backup, doctor, verify_backup


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    debrief_flags_unknown = False
    for name in ("doctor", "backup", "verify-backup", "decisions", "retrieve", "feedback", "evidence", "debrief", "point"):
        command = commands.add_parser(name)
        command.add_argument("--json", action="store_true", help="Emit the complete structured report")
        if name == "verify-backup":
            command.add_argument("snapshot", type=Path)
        else:
            command.add_argument("--vault", help="Explicit vault root; defaults to the current vault")
        if name == 'evidence':
            command.add_argument('--from', dest='from_day')
            command.add_argument('--to', dest='to_day')
            command.add_argument('--mode', choices=['wake','weekly','reentry'], default='wake')
        if name == 'debrief':
            try:
                telemetry_port.require('wake_debrief').add_arguments(command)
            except telemetry_port.TelemetryUnavailable:
                debrief_flags_unknown = True  # running `debrief` reports the missing module
        if name == 'point':
            try:
                # The kinds an operator logs by hand; voice dumps, text notes, and declared rest arrive by other paths.
                kinds = [k for k in telemetry_port.require('pulse_store').POINT_KINDS if k not in ('voice_dump', 'text_note', 'rest_declared')]
            except telemetry_port.TelemetryUnavailable:
                kinds = None  # running `point` reports the missing module
            command.add_argument('--kind', choices=kinds)
            command.add_argument('--at', help='Timestamp (HH:MM, YYYY-MM-DD HH:MM, YYYY-MM-DDTHH:MM, or Unix seconds)')
            command.add_argument('--span', nargs=2, metavar=('START', 'END'), help='Paired off-PC work span (records hard_work_start then done)')
        if name == 'decisions':
            command.add_argument('--query')
            command.add_argument('--status', choices=['accepted', 'proposed', 'superseded', 'unresolved'])
            command.add_argument('--limit', type=int, default=20)
        if name == 'retrieve':
            command.add_argument('--query', required=True)
            command.add_argument('--method', choices=['exact', 'semantic', 'auto', 'hybrid'], default='exact')
            command.add_argument('--top-k', type=int, default=5)
        if name == 'feedback':
            filters = command.add_mutually_exclusive_group()
            filters.add_argument('--session', dest='session_id')
            filters.add_argument('--card', dest='card_id')
            filters.add_argument('--concept', dest='concept_path')
    # parse_args is parse_known_args plus this error; the one exception is `debrief`
    # without telemetry, whose flags are unknown and whose missing module is the real error.
    arguments, extra = parser.parse_known_args(argv)
    if extra and not (arguments.command == 'debrief' and debrief_flags_unknown):
        parser.error(f"unrecognized arguments: {' '.join(extra)}")
    try:
        if arguments.command == 'evidence':
            report = telemetry_port.compile_evidence(vault_root.require(explicit=arguments.vault), arguments.from_day, arguments.to_day, mode=arguments.mode)
        elif arguments.command == 'debrief':
            report = telemetry_port.require('wake_debrief').command(vault_root.require(explicit=arguments.vault), arguments)
        elif arguments.command == 'point':
            store = telemetry_port.require('pulse_store')
            vault = vault_root.require(explicit=arguments.vault)
            now_ts = int(dt.datetime.now().timestamp())
            if arguments.span:
                if arguments.kind or arguments.at:
                    raise ValueError('Use either --kind/--at or --span, not both')
                start_ts = store.parse_timestamp(arguments.span[0], allow_unix=True)
                end_default = dt.datetime.fromtimestamp(start_ts).date()
                end_ts = store.parse_timestamp(arguments.span[1], default_date=end_default, allow_unix=True)
                day = store.validate_span(vault, start_ts, end_ts, max_ts=now_ts + 60)
                if not store.db_path(vault).is_file():
                    store.initialize(vault)
                store.point(vault, start_ts, 'hard_work_start', source='cli')
                store.point(vault, end_ts, 'done', source='cli')
                events = [
                    {'kind': 'hard_work_start', 'event_ts': start_ts, 'local_time': dt.datetime.fromtimestamp(start_ts).isoformat(timespec='seconds'), 'waking_day': day},
                    {'kind': 'done', 'event_ts': end_ts, 'local_time': dt.datetime.fromtimestamp(end_ts).isoformat(timespec='seconds'), 'waking_day': day},
                ]
            else:
                if not arguments.kind or not arguments.at:
                    raise ValueError('Requires --kind and --at, or --span START END')
                ts = store.parse_timestamp(arguments.at, allow_unix=True)
                if ts > now_ts + 60:
                    raise ValueError('Future timestamps cannot be logged')
                if not store.db_path(vault).is_file():
                    store.initialize(vault)
                day = store.point(vault, ts, arguments.kind, source='cli')
                events = [{'kind': arguments.kind, 'event_ts': ts, 'local_time': dt.datetime.fromtimestamp(ts).isoformat(timespec='seconds'), 'waking_day': day}]
            report = {'status': 'pass', 'waking_day': day, 'events': events}
        elif arguments.command == "doctor":
            report = doctor(vault_root.require(explicit=arguments.vault))
        elif arguments.command == "backup":
            snapshot = create_backup(vault_root.require(explicit=arguments.vault))
            report = {"status": "pass", "snapshot": str(snapshot), "verification": "not-yet-run"}
        elif arguments.command == 'decisions':
            from decision_memory import query_decisions
            report = query_decisions(vault_root.require(explicit=arguments.vault), arguments.query, arguments.status, arguments.limit)
        elif arguments.command == 'retrieve':
            from retrieval import retrieve_evidence
            report = asdict(retrieve_evidence(vault_root.require(explicit=arguments.vault), arguments.query,
                                             method=arguments.method, top_k=arguments.top_k))
            report['status'] = 'pass' if report['outcome'] == 'ok' else 'warn'
        elif arguments.command == 'feedback':
            from study.feedback import read_feedback
            report = read_feedback(vault_root.require(explicit=arguments.vault), arguments.session_id,
                                   arguments.card_id, arguments.concept_path)
        else:
            report = verify_backup(arguments.snapshot)
    except (OSError, ValueError, sqlite3.Error) as error:
        report = {"status": "fail", "detail": str(error)}
    except telemetry_port.TelemetryUnavailable as error:
        if arguments.json:
            print(json.dumps({"status": "unavailable", "detail": str(error)}, ensure_ascii=False))
        else:
            print(f"{arguments.command}: {error}", file=sys.stderr)
        return 2
    if arguments.json:
        print(json.dumps(report, indent=None if arguments.command == 'evidence' else 2, ensure_ascii=False))
    else:
        print(f"{arguments.command}: {report['status']}")
        for field in ("snapshot", "verification", "restoration", "detail", "scope"):
            if field in report:
                print(f"{field}: {report[field]}")
        if arguments.command == 'evidence':
            print(json.dumps(report, ensure_ascii=False))
        if arguments.command == 'debrief':
            print(json.dumps(report, ensure_ascii=False))
        if arguments.command == 'point' and report['status'] == 'pass':
            print(f"waking_day: {report['waking_day']}")
            for ev in report.get('events', []):
                print(f"  {ev['kind']}: {ev['local_time']}")
        for store in report.get("stores", []):
            print(f"  {store.get('path', store.get('source'))}: {store['status']} ({store['classification']})")
        for decision in report.get('decisions', []):
            status = decision['status']
            print(f"  {decision['doc_path']}: {getattr(status, 'value', status)} — {decision['decision_text']}")
        for item in report.get('items', []):
            print(f"  {item['source_path']}:{item['line_start']}-{item['line_end']} [{item['outcome']}] {item['excerpt']}")
        if 'total_committed_attempts' in report:
            print(f"Committed attempts: {report['total_committed_attempts']}")
            for category in ('observations', 'hypotheses', 'suggested_exercises'):
                for item in report[category]:
                    print(f"  {category}: {item.get('summary', item.get('rationale', ''))}")
        for limitation in report.get('limitations', []):
            print(f'Limitation: {limitation}')
        if report["status"] != "pass":
            print("Use --json for check details. No repairs or live restoration performed.")
    return {"pass": 0, "warn": 2, "unknown": 2, "fail": 1}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
