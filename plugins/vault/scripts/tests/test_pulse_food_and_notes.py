"""Meal/Snack taps, CON_FOOD_NEAR_SLEEP, shared note appender, and plain text notes."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path

import day_evidence
import pulse_store as store
import pulse_telegram as telegram


DAY = '2026-11-13'
NEXT = '2026-11-14'


def ts(hour, minute=0, day=DAY):
    return int(dt.datetime.fromisoformat(f'{day}T{int(hour):02d}:{minute:02d}:00').timestamp())


class FakeTelegram:
    def __init__(self):
        self.sent = []

    def call(self, method, payload):
        self.sent.append((method, payload))
        return {}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.v = Path(self.tmp.name)
        store.initialize(self.v)
        self.transport = FakeTelegram()
        self.bot = telegram.Telegram(self.v, {42}, self.transport)
        self.uid = 0

    def tearDown(self):
        self.tmp.cleanup()

    def send(self, text, msg_ts, *, update_id=None, message_id=None):
        if update_id is None:
            self.uid += 1
            update_id = self.uid
        if message_id is None:
            message_id = update_id
        before = len(self.transport.sent)
        self.bot.drain(
            [{'update_id': update_id, 'message': {'message_id': message_id, 'date': msg_ts, 'chat': {'id': 42}, 'text': text}}],
            msg_ts,
        )
        return self.transport.sent[-1][1]['text'] if len(self.transport.sent) > before else None

    def points(self):
        return sorted(store.snapshot(self.v)['point_events'], key=lambda p: (p['event_ts'], p['id']))


class FoodTapTests(Base):
    def test_meal_and_snack_buttons_record_points(self):
        self.send('Meal', ts(13, 10))
        self.send('Snack', ts(16, 45))
        rows = self.points()
        self.assertEqual(
            [(r['event_kind'], r['event_ts'], r['source']) for r in rows],
            [('meal', ts(13, 10), 'telegram_button'), ('snack', ts(16, 45), 'telegram_button')],
        )

    def test_meal_snack_commands_backfill(self):
        reply = self.send('meal 13:10', ts(15, 0))
        self.assertEqual(reply, f'Logged Meal at 13:10 (waking day {DAY}).')
        reply_snack = self.send('/snack 14:20', ts(15, 0))
        self.assertEqual(reply_snack, f'Logged Snack at 14:20 (waking day {DAY}).')
        rows = self.points()
        self.assertEqual(
            [(r['event_kind'], r['event_ts'], r['source']) for r in rows],
            [('meal', ts(13, 10), 'telegram_backfill'), ('snack', ts(14, 20), 'telegram_backfill')],
        )

    def test_undo_removes_a_meal(self):
        self.send('Meal', ts(13, 10))
        reply = self.send('/undo', ts(13, 15))
        self.assertIn('Undid Meal', reply)
        self.assertEqual([r for r in self.points() if r['event_kind'] == 'meal'], [])

    def test_body_day_lists_food_times(self):
        store.point(self.v, ts(8, 0), 'awake')
        body_empty = day_evidence.compile_evidence(self.v, DAY, DAY, as_of=ts(22, 0))['body'][DAY]
        self.assertEqual(body_empty['meals'], [])
        self.assertEqual(body_empty['snacks'], [])
        store.point(self.v, ts(13, 10), 'meal')
        store.point(self.v, ts(21, 30), 'snack')
        body = day_evidence.compile_evidence(self.v, DAY, DAY, as_of=ts(22, 0))['body'][DAY]
        self.assertEqual(body['meals'], ['13:10'])
        self.assertEqual(body['snacks'], ['21:30'])

    def test_keyboard_matches_labels(self):
        self.assertEqual(
            sorted(telegram.BUTTONS),
            sorted(label for row in telegram.KEYBOARD for label in row),
        )
        rows = [[cell['text'] for cell in row] for row in telegram.keyboard_rows()]
        self.assertIn(['Meal', 'Snack'], rows)
        self.assertEqual(rows.index(['Meal', 'Snack']), rows.index(['Off the rails', 'Joint']) + 1)


class FoodNearSleepTests(Base):
    def note(self, fm='status: active\n'):
        path = self.v / f'40_Journal/{DAY}.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'---\n{fm}---\n', encoding='utf-8')
        return path

    def test_snack_within_three_hours_of_sleep_flags(self):
        store.point(self.v, ts(8, 0), 'awake')
        store.point(self.v, ts(1, 30, NEXT), 'snack')
        store.point(self.v, ts(3, 0, NEXT), 'sleep')
        store.point(self.v, ts(10, 0, NEXT), 'awake')
        snack_id = next(p['id'] for p in self.points() if p['event_kind'] == 'snack')
        sleep_id = next(p['id'] for p in self.points() if p['event_kind'] == 'sleep')
        cons = day_evidence.compile_evidence(self.v, DAY, DAY, as_of=ts(11, 0, NEXT))['contradictions']
        food = next((c for c in cons if c['id'] == 'CON_FOOD_NEAR_SLEEP'), None)
        self.assertIsNotNone(food)
        self.assertEqual(food['summary'], 'Food tapped within 3 h before the tapped Sleep (health Axis 2).')
        self.assertIn(f'activity.sqlite:point_events:{snack_id}', food['sources'])
        self.assertIn(f'activity.sqlite:point_events:{sleep_id}', food['sources'])

    def test_meal_four_hours_before_sleep_is_clean(self):
        store.point(self.v, ts(8, 0), 'awake')
        store.point(self.v, ts(22, 0), 'meal')
        store.point(self.v, ts(2, 30, NEXT), 'sleep')
        store.point(self.v, ts(10, 0, NEXT), 'awake')
        cons = day_evidence.compile_evidence(self.v, DAY, DAY, as_of=ts(11, 0, NEXT))['contradictions']
        self.assertNotIn('CON_FOOD_NEAR_SLEEP', [c['id'] for c in cons])

    def test_no_sleep_tap_no_flag(self):
        store.point(self.v, ts(8, 0), 'awake')
        store.point(self.v, ts(1, 30, NEXT), 'snack')
        store.point(self.v, ts(10, 0, NEXT), 'awake')
        cons = day_evidence.compile_evidence(self.v, DAY, DAY, as_of=ts(11, 0, NEXT))['contradictions']
        self.assertNotIn('CON_FOOD_NEAR_SLEEP', [c['id'] for c in cons])

    def test_no_food_tap_no_flag(self):
        store.point(self.v, ts(8, 0), 'awake')
        store.point(self.v, ts(3, 0, NEXT), 'sleep')
        store.point(self.v, ts(10, 0, NEXT), 'awake')
        cons = day_evidence.compile_evidence(self.v, DAY, DAY, as_of=ts(11, 0, NEXT))['contradictions']
        self.assertNotIn('CON_FOOD_NEAR_SLEEP', [c['id'] for c in cons])

    def test_food_rule_ranks_after_operator_rules(self):
        from pulse_daemon import Sampler
        self.note('status: active\nstudy-output: Solve\nstudy-window: {start: "09:00", end: "12:00"}\n')
        store.point(self.v, ts(8, 0), 'awake')
        s = Sampler(self.v)
        s.tick(ts(10, 0), 'g', 'Game', 0, 'game', True)
        s.tick(ts(10, 1), 'g', 'Game', 0, 'game', True)
        s.close()
        store.point(self.v, ts(1, 30, NEXT), 'snack')
        store.point(self.v, ts(3, 0, NEXT), 'sleep')
        store.point(self.v, ts(10, 0, NEXT), 'awake')
        cons = day_evidence.compile_evidence(self.v, DAY, DAY, as_of=ts(11, 0, NEXT))['contradictions']
        by_id = {c['id']: c for c in cons}
        self.assertIn('CON_GAME_DURING_WINDOW', by_id)
        self.assertIn('CON_FOOD_NEAR_SLEEP', by_id)
        self.assertGreater(by_id['CON_FOOD_NEAR_SLEEP']['rank'], by_id['CON_GAME_DURING_WINDOW']['rank'])


class AppendEntryTests(Base):
    def test_append_entry_frozen_returns_false_and_writes_nothing(self):
        note = self.v / f'40_Journal/{DAY}.md'
        note.parent.mkdir(parents=True, exist_ok=True)
        note.write_text('---\nstatus: frozen\n---\n\n## Voice dump\n', encoding='utf-8')
        before = note.read_bytes()
        result = self.bot._append_entry(DAY, '<!-- text:1 -->', '[12:00 · text] hi <!-- text:1 -->')
        self.assertIs(result, False)
        self.assertEqual(note.read_bytes(), before)


class TextNoteTests(Base):
    def note(self, fm='status: active\n', body=''):
        path = self.v / f'40_Journal/{DAY}.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'---\n{fm}---\n{body}', encoding='utf-8')
        return path

    def test_plain_text_becomes_a_note_and_is_appended(self):
        note = self.note()
        reply = self.send('tired, skipped lunch', ts(14, 15))
        rows = store.snapshot(self.v)['text_notes']
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['text'], 'tired, skipped lunch')
        self.assertEqual(rows[0]['appended_to_note'], 1)
        content = note.read_text(encoding='utf-8')
        self.assertIn('## Voice dump', content)
        self.assertIn('[14:15 · text] tired, skipped lunch <!-- text:', content)
        self.assertEqual(reply, f'Noted at 14:15 (waking day {DAY}).')

    def test_retried_update_stores_one_note(self):
        note = self.note()
        self.send('retried note', ts(14, 20), update_id=50, message_id=50)
        self.send('retried note', ts(14, 20), update_id=51, message_id=50)
        rows = store.snapshot(self.v)['text_notes']
        self.assertEqual(len(rows), 1)
        content = note.read_text(encoding='utf-8')
        self.assertEqual(content.count('<!-- text:50 -->'), 1)

    def test_command_text_is_not_a_note(self):
        reply = self.send('water 14:00', ts(14, 30))
        self.assertIn('Logged Water at 14:00', reply)
        self.assertEqual(store.snapshot(self.v)['text_notes'], [])

    def test_unparsed_command_like_text_is_a_note(self):
        self.note()
        reply = self.send('watr 14:00', ts(14, 30))
        rows = store.snapshot(self.v)['text_notes']
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['text'], 'watr 14:00')
        self.assertTrue(reply.startswith('Noted'))

    def test_frozen_day_keeps_note_in_store(self):
        note = self.note('status: frozen\n')
        before = note.read_bytes()
        reply = self.send('late thought', ts(14, 40))
        rows = store.snapshot(self.v)['text_notes']
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['appended_to_note'], 0)
        self.assertEqual(note.read_bytes(), before)
        self.assertIn('frozen', reply.lower())

    def test_text_note_counts_as_output_claim(self):
        self.note('status: active\nstudy-output: Finish the AWA essay\n')
        store.point(self.v, ts(8, 0), 'awake')
        self.send('finished the AWA essay', ts(15, 0))
        packet = day_evidence.compile_evidence(self.v, DAY, DAY, as_of=ts(20, 0))
        self.assertEqual(len(packet['text_notes']), 1)
        self.assertEqual(packet['text_notes'][0]['text'], 'finished the AWA essay')
        con = next((c for c in packet['contradictions'] if c['id'] == 'CON_OUTPUT_UNCORROBORATED'), None)
        self.assertIsNotNone(con)
        self.assertIn(f'40_Journal/{DAY}.md:voice-dump', con['sources'])

    def test_undo_ignores_text_notes(self):
        self.note()
        self.send('Water', ts(14, 0))
        self.send('just a note', ts(14, 5))
        reply = self.send('/undo', ts(14, 6))
        self.assertIn('Undid Water', reply)
        self.assertEqual([p for p in self.points() if p['event_kind'] == 'water'], [])
        self.assertEqual(len(store.snapshot(self.v)['text_notes']), 1)


if __name__ == '__main__':
    unittest.main()
