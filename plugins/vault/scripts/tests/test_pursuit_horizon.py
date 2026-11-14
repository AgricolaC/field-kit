"""One horizon: a single collector, one status vocabulary, no silent drops."""
import datetime as dt
import contextlib
import importlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import horizon
import life_hq
import lint
import pursuit_horizon as ph

REF = dt.date(2026, 11, 14)


def pursuit(root, rel, status='active', target=None, milestones=(), extra=''):
    path = root / rel / 'PURSUIT.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ['---', f'pursuit-id: {rel.replace("/", "-")}']
    if status is not None:
        lines.append(f'status: {status}')
    if target is not None:
        lines.append(f'target-date: {target}')
    if milestones:
        lines.append('milestones:')
        for date, event, done in milestones:
            lines.append(f'  - {{date: {date}, event: "{event}"' + (', done: true' if done else '') + '}')
    lines.append(extra)
    lines += ['---', f'# {rel}', '']
    path.write_text('\n'.join(lines), encoding='utf-8')
    return path


class HorizonCollectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='test_pursuit_horizon_')
        self.root = Path(self.tmp)
        self.addCleanup(shutil.rmtree, self.tmp, True)
        (self.root / '60_Projects').mkdir()

    def test_vocabulary_is_one_constant(self):
        self.assertEqual(ph.STATUSES, ('active', 'queued', 'paused', 'completed', 'archived'))

    def test_stable_pursuit_with_done_milestone_is_not_overdue_in_either_script(self):
        pursuit(self.root, '60_Projects/field-kit', status='stable', target='2026-10-07',
                milestones=[('2026-10-07', 'Shipped', True)])
        hz = horizon.scan_horizon(self.root, reference_date=REF)
        hq = life_hq.scan_life_hq(self.root, ref_date=REF)
        self.assertEqual(hz['deadlines'], [])
        self.assertEqual(hz['milestones'], [])
        self.assertEqual([i for i in hq['items'] if i['type'] in ('deadline', 'milestone')], [])
        self.assertEqual([p['kind'] for p in hz['problems']], ['legacy-status'])
        self.assertEqual([p['kind'] for p in hq['problems']], ['legacy-status'])

    def test_both_scripts_agree_on_every_status(self):
        for status in ph.STATUSES + ('stable', 'done', 'concluded', 'bogus'):
            root = self.root / status
            (root / '60_Projects').mkdir(parents=True)
            pursuit(root, '60_Projects/p', status=status, target='2026-11-01',
                    milestones=[('2026-11-02', 'Open one', False)])
            hz = horizon.scan_horizon(root, reference_date=REF)
            hq = life_hq.scan_life_hq(root, ref_date=REF)
            hz_open = sorted([('deadline', d['target_date']) for d in hz['deadlines']] +
                             [('milestone', m['date']) for m in hz['milestones']])
            hq_open = sorted((i['type'], i['date']) for i in hq['items'] if i['type'] in ('deadline', 'milestone') and not i['completed'])
            self.assertEqual(hz_open, hq_open, status)
            self.assertEqual(bool(hz_open), status == 'active', status)

    def test_non_iso_dates_are_reported_never_dropped_silently(self):
        pursuit(self.root, '60_Projects/lang', status='queued', target='"July 2027 (Summer Session)"',
                milestones=[('"next spring"', 'Mock exam', False)])
        out = ph.collect(self.root, REF)
        problems = {(p['kind'], p['field']) for p in out['problems']}
        self.assertEqual(problems, {('non-iso-date', 'target-date'), ('non-iso-date', 'milestones[0].date')})
        self.assertIn('July 2027', json.dumps(out['problems']))
        self.assertEqual(horizon.scan_horizon(self.root, reference_date=REF)['problems'], out['problems'])

    def test_unknown_and_missing_status_are_flagged_and_non_active(self):
        pursuit(self.root, '60_Projects/a', status='bogus', target='2026-11-20')
        pursuit(self.root, '60_Projects/b', status=None, target='2026-11-21')
        out = ph.collect(self.root, REF)
        self.assertEqual(sorted((p['kind'], p['file']) for p in out['problems']),
                         [('missing-status', '60_Projects/b/PURSUIT.md'), ('unknown-status', '60_Projects/a/PURSUIT.md')])
        self.assertEqual([i['file'] for i in out['items']], ['60_Projects/b/PURSUIT.md'])  # missing reads as active

    def test_same_milestone_in_two_pursuits_is_flagged_once(self):
        pursuit(self.root, '60_Projects/a', milestones=[('2026-11-20', 'Pay  rent!', False)])
        pursuit(self.root, '60_Projects/b', milestones=[('2026-11-20', 'pay rent', False)])
        pursuit(self.root, '60_Projects/c', milestones=[('2026-11-21', 'pay rent', False)])
        dupes = [p for p in ph.collect(self.root, REF)['problems'] if p['kind'] == 'duplicate-milestone']
        self.assertEqual(len(dupes), 1)
        self.assertIn('60_Projects/a/PURSUIT.md', dupes[0]['message'])
        self.assertIn('60_Projects/b/PURSUIT.md', dupes[0]['message'])

    def test_aspirational_target_date_is_no_deadline_in_both_scripts(self):
        pursuit(self.root, '60_Projects/gre', target='2026-11-23', extra='sitting-status: aspirational')
        self.assertEqual(horizon.scan_horizon(self.root, reference_date=REF)['deadlines'], [])
        self.assertEqual([i for i in life_hq.scan_life_hq(self.root, ref_date=REF)['items'] if i['type'] == 'deadline'], [])

    def test_long_frontmatter_past_4kb_is_not_truncated(self):
        pad = '\n'.join(f'note-{i}: {"x" * 60}' for i in range(80))
        pursuit(self.root, '60_Projects/long', target='2026-11-20', extra=pad)
        self.assertEqual(len(horizon.scan_horizon(self.root, reference_date=REF)['deadlines']), 1)

    def test_horizon_json_schema_and_idempotent_write(self):
        pursuit(self.root, '60_Projects/a', target='2026-11-20', milestones=[('2026-11-10', 'Done thing', True)])
        now = dt.datetime(2026, 11, 14, 9, 0, 0)
        self.assertEqual(ph.write_horizon_json(self.root, REF, now=now), 'written')
        path = self.root / '.understory/horizon.json'
        data = json.loads(path.read_text())
        self.assertEqual(set(data), {'generated_at', 'reference_date', 'items', 'problems'})
        self.assertEqual(set(data['items'][0]), {'kind', 'pursuit_id', 'title', 'date', 'days', 'done', 'file'})
        self.assertEqual([(i['kind'], i['days'], i['done']) for i in data['items']], [('milestone', -4, True), ('deadline', 6, False)])
        before = path.read_bytes()
        self.assertEqual(ph.write_horizon_json(self.root, REF, now=now + dt.timedelta(hours=3)), 'unchanged')
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(ph.write_horizon_json(self.root, REF + dt.timedelta(days=1), now=now + dt.timedelta(days=1)), 'written')


class LintPursuitMetadataTests(unittest.TestCase):
    def test_lint_reports_status_dates_and_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pursuit(root, '60_Projects/a', status='stable', target='"July 2027 (Summer Session)"',
                    milestones=[('2026-11-20', 'Same', False)])
            pursuit(root, '60_Projects/b', status='bogus', milestones=[('2026-11-20', 'same', False)])
            issues = lint._detect_pursuit_metadata(root)
            self.assertEqual(sorted(i.subtype for i in issues),
                             ['duplicate-milestone', 'legacy-status', 'non-iso-date', 'unknown-status'])
            self.assertTrue(all(i.type == 'pursuit_metadata' for i in issues))
            report = lint.lint_vault(root)
            self.assertEqual(sum(1 for i in report.issues if i.type == 'pursuit_metadata'), 4)


class AtlasRefreshTests(unittest.TestCase):
    ATLAS = ('# Atlas\n\n```dataviewjs\nx\n```\n\n<!-- LIFE_HQ_START -->\nstale\n<!-- LIFE_HQ_END -->\n\n'
             '## Roster\n| a | b |\n')

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='test_atlas_refresh_')
        self.root = Path(self.tmp)
        self.addCleanup(shutil.rmtree, self.tmp, True)
        (self.root / '60_Projects').mkdir()
        pursuit(self.root, '60_Projects/a', target='2026-11-20', milestones=[('2026-11-16', 'Visit agency', False)])
        (self.root / '00_Life_Atlas.md').write_text(self.ATLAS, encoding='utf-8')
        self.daemon = importlib.import_module('pulse_daemon')
        self.store = importlib.import_module('pulse_store')
        self.store.initialize(self.root)

    def test_refresh_writes_json_and_only_the_marked_block_then_goes_quiet(self):
        atlas = self.root / '00_Life_Atlas.md'
        first = self.daemon.refresh_horizon(self.root, '2026-11-14')
        self.assertEqual(first, {'horizon_json': 'written', 'atlas': 'synced'})
        text = atlas.read_text(encoding='utf-8')
        head, rest = text.split('<!-- LIFE_HQ_START -->')
        _, tail = rest.split('<!-- LIFE_HQ_END -->')
        self.assertEqual(head + '<!-- LIFE_HQ_START -->' + '<!-- LIFE_HQ_END -->' + tail,
                         self.ATLAS.replace('\nstale\n', ''))
        self.assertIn('Visit agency', text)
        mtime = atlas.stat().st_mtime_ns
        second = self.daemon.refresh_horizon(self.root, '2026-11-14')
        self.assertEqual(second, {'horizon_json': 'unchanged', 'atlas': 'unchanged'})
        self.assertEqual(atlas.stat().st_mtime_ns, mtime)

    def test_new_waking_day_triggers_one_refresh(self):
        calls = []
        refresher = self.daemon.HorizonRefresher(self.root, run=lambda day: calls.append(day) or {})
        refresher.tick('2026-11-14', now=1000)
        refresher.tick('2026-11-14', now=1030)
        refresher.tick('2026-11-15', now=1060)
        self.assertEqual(calls, ['2026-11-14', '2026-11-15'])
        again = self.daemon.HorizonRefresher(self.root, run=lambda day: calls.append(day) or {})
        again.tick('2026-11-15', now=2000)  # restart on the same Waking Day: stored state says done
        self.assertEqual(calls, ['2026-11-14', '2026-11-15'])

    def test_failed_refresh_retries_later_and_never_raises(self):
        attempts = []
        def boom(day):
            attempts.append(day)
            raise OSError('disk')
        refresher = self.daemon.HorizonRefresher(self.root, run=boom, retry_seconds=600)
        with contextlib.redirect_stderr(io.StringIO()) as err:
            refresher.tick('2026-11-14', now=1000)
            refresher.tick('2026-11-14', now=1100)
            refresher.tick('2026-11-14', now=1700)
        self.assertIn('OSError', err.getvalue())
        self.assertEqual(attempts, ['2026-11-14', '2026-11-14'])


if __name__ == '__main__':
    unittest.main()
