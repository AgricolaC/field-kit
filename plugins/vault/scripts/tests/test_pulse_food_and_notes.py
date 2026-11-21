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


if __name__ == '__main__':
    unittest.main()
