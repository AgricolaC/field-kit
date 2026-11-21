"""Sleep/Joint buttons, the one-message night statement, /undo, and tap-only sleep/wake."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path

import day_evidence
import pulse_store as store
import pulse_telegram as telegram
import wake_debrief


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

    def send(self, text, msg_ts):
        self.uid += 1
        self.bot.drain([{'update_id': self.uid, 'message': {'message_id': self.uid, 'date': msg_ts, 'chat': {'id': 42}, 'text': text}}], msg_ts)
        return self.transport.sent[-1][1]['text'] if self.transport.sent else None

    def kinds(self):
        return [(p['event_kind'], p['event_ts']) for p in sorted(store.snapshot(self.v)['point_events'], key=lambda p: p['event_ts'])]


class ButtonsAndCommandsTests(Base):
    def test_sleep_and_joint_buttons_record_points_and_keyboard_pairs_rows(self):
        self.send('Joint', ts(22))
        self.send('Sleep', ts(23, 30))
        self.assertEqual(self.kinds(), [('joint', ts(22)), ('sleep', ts(23, 30))])
        self.assertEqual(telegram.keyboard_rows(), [
            [{'text': 'Awake'}, {'text': 'Sleep'}],
            [{'text': 'Hard work start'}, {'text': 'Done'}],
            [{'text': 'Off the rails'}, {'text': 'Joint'}],
            [{'text': 'Meal'}, {'text': 'Snack'}],
            [{'text': 'Water'}, {'text': 'Supplements'}, {'text': 'Brush'}],
            [{'text': 'Skin care'}, {'text': 'Push-ups'}, {'text': 'Squats'}],
            [{'text': 'Ready tomorrow'}],
        ])

    def test_ready_tomorrow_button_records_point_and_confirms(self):
        reply = self.send('Ready tomorrow', ts(21, 40))
        self.assertEqual(self.kinds(), [('ready_tomorrow', ts(21, 40))])
        self.assertEqual(reply, f'Logged Ready tomorrow at 21:40 (waking day {DAY}).')

    def test_ready_tomorrow_tap_can_be_undone(self):
        self.send('Ready tomorrow', ts(21, 40))
        reply = self.send('/undo', ts(21, 41))
        self.assertEqual(self.kinds(), [])
        self.assertIn('Undid Ready tomorrow', reply)

    def test_ready_tomorrow_text_backfills_a_time(self):
        reply = self.send('ready tomorrow 21:40', ts(22, 5))
        self.assertEqual(self.kinds(), [('ready_tomorrow', ts(21, 40))])
        self.assertEqual(reply, f'Logged Ready tomorrow at 21:40 (waking day {DAY}).')

    def test_clock_only_sleep_later_than_now_means_last_night(self):
        reply = self.send('sleep 23:50', ts(10, day=NEXT))
        self.assertEqual(self.kinds(), [('sleep', ts(23, 50))])
        self.assertIn('2026-11-13 23:50', reply)
        self.send('slept at 02:40', ts(10, day=NEXT))
        self.assertIn(('sleep', ts(2, 40, NEXT)), self.kinds())

    def test_night_statement_logs_sleep_and_wake_and_rolls_sleep_back(self):
        reply = self.send('slept 23:50 woke 08:15', ts(10, day=NEXT))
        self.assertEqual(self.kinds(), [('sleep', ts(23, 50)), ('awake', ts(8, 15, NEXT))])
        self.assertIn('(8.4 h)', reply)
        self.send('slept 02:40, woke up at 10:15', ts(11, day=NEXT))
        self.assertIn(('sleep', ts(2, 40, NEXT)), self.kinds())

    def test_night_statement_rejects_future_wake_and_overlong_nights(self):
        before = self.kinds()
        self.assertIn('Future', self.send('slept 02:00 woke 12:00', ts(10, day=NEXT)))
        self.assertIn('18 h', self.send('slept 2026-11-12 09:00 woke 08:00', ts(10, day=NEXT)))
        self.assertEqual(self.kinds(), before)

    def test_woke_alias_and_prose_stays_prose(self):
        self.send('woke up 09:05', ts(12))
        self.send('slept badly', ts(12))
        self.assertEqual(self.kinds(), [('awake', ts(9, 5)), ('text_note', ts(12))])


class UndoTests(Base):
    def test_undo_removes_last_telegram_event_then_the_one_before(self):
        self.send('Awake', ts(8))
        self.send('Joint', ts(9))
        self.assertEqual(self.send('/undo', ts(9, 1)), f'Undid Joint 09:00 (waking day {DAY}).')
        self.assertEqual(self.kinds(), [('awake', ts(8))])
        self.send('undo', ts(9, 2))
        self.assertEqual(self.kinds(), [])
        self.assertEqual(self.send('/undo', ts(9, 3)), 'Nothing to undo.')

    def test_undo_removes_a_whole_span_or_night_and_never_cli_or_voice(self):
        store.point(self.v, ts(7), 'awake', source='cli')
        store.point(self.v, ts(7, 30), 'voice_dump', 'telegram_voice', external_key='voice:9')
        self.send('work 09:00-11:00', ts(12))
        self.send('/undo', ts(12, 1))
        self.assertEqual([k for k, _ in self.kinds()], ['awake', 'voice_dump'])
        self.send('slept 23:00 woke 07:00', ts(8, day=NEXT))
        reply = self.send('/undo', ts(8, 1, NEXT))
        self.assertIn('Sleep 2026-11-13 23:00, Awake 07:00', reply)
        self.assertEqual(self.send('/undo', ts(8, 2, NEXT)), 'Nothing to undo.')
        self.assertEqual([k for k, _ in self.kinds()], ['awake', 'voice_dump'])

    def test_retried_undo_deletes_only_once(self):
        self.send('Awake', ts(8))
        self.send('Joint', ts(9))
        first = store.undo_last(self.v, 'telegram:77')
        again = store.undo_last(self.v, 'telegram:77')
        self.assertEqual(first, again)
        self.assertEqual(self.kinds(), [('awake', ts(8))])

    def test_undo_refuses_events_of_a_frozen_day(self):
        self.send('Joint', ts(9))
        (self.v / '40_Journal').mkdir()
        (self.v / f'40_Journal/{DAY}.md').write_text('---\nstatus: frozen\n---\n', encoding='utf-8')
        self.assertIn('frozen day', self.send('/undo', ts(9, 5)))
        self.assertEqual(self.kinds(), [('joint', ts(9))])

    def test_undoing_an_awake_moves_its_session_back(self):
        store.point(self.v, ts(8), 'awake', source='cli')
        self.send('Awake', ts(7, day=NEXT))
        later = store.point(self.v, ts(7, 30, NEXT), 'joint', source='cli')
        self.assertEqual(later, NEXT)
        self.send('/undo', ts(7, 40, NEXT))
        joint = next(p for p in store.snapshot(self.v)['point_events'] if p['event_kind'] == 'joint')
        self.assertEqual(joint['waking_day'], DAY)  # the 2026-11-13 wake owns it again (within 24 h)


class TapOnlySleepTests(Base):
    def note(self, body='biometrics:\n  wake-time: null\n  sleep-time: null\n  sleep-duration-hours: null\ngear-5:\n  cannabis-doses: null\n'):
        path = self.v / f'40_Journal/{DAY}.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'---\nstatus: active\n{body}---\nbody\n', encoding='utf-8')
        return path

    def test_mac_power_events_never_become_sleep_or_wake(self):
        store.power(self.v, [{'event_ts': ts(23), 'event_type': 'Sleep', 'source_line': 's'},
                             {'event_ts': ts(9, day=NEXT), 'event_type': 'UserWake', 'source_line': 'w'}])
        values = wake_debrief.prefill(self.v, DAY)
        self.assertIsNone(values['wake-time'])
        self.assertIsNone(values['sleep-time'])
        self.assertIsNone(values['sleep-duration-hours'])

    def test_taps_fill_wake_sleep_duration_and_joints_but_not_naps(self):
        store.point(self.v, ts(1, 0), 'sleep')            # previous night
        store.point(self.v, ts(8, 30), 'awake')
        store.point(self.v, ts(15), 'sleep')              # nap
        store.point(self.v, ts(16), 'awake')
        store.point(self.v, ts(21), 'joint')
        store.point(self.v, ts(22), 'joint')
        store.point(self.v, ts(0, 40, NEXT), 'sleep')     # the night that ends the day
        store.point(self.v, ts(9, day=NEXT), 'awake')
        values = wake_debrief.prefill(self.v, DAY)
        self.assertEqual(values['wake-time'], '08:30')
        self.assertEqual(values['sleep-time'], '00:40')
        self.assertEqual(values['sleep-duration-hours'], 7.5)
        self.assertEqual(values['cannabis-doses'], 2)
        path = self.note()
        wake_debrief.write_prefill(self.v, DAY)
        text = path.read_text(encoding='utf-8')
        self.assertIn('sleep-duration-hours: 7.5', text)
        self.assertIn('cannabis-doses: 2', text)
        body = day_evidence.compile_evidence(self.v, DAY, DAY, as_of=ts(10, day=NEXT))['body'][DAY]
        self.assertEqual(body, {'wake': '08:30', 'sleep': '00:40', 'sleep_hours': 7.5, 'joints': ['21:00', '22:00'], 'meals': [], 'snacks': [], 'counts': {}})

    def test_no_joint_tap_is_not_zero_joints_and_awake_between_blocks_duration(self):
        store.point(self.v, ts(1), 'sleep')
        store.point(self.v, ts(5), 'awake')
        store.point(self.v, ts(5, 30, NEXT), 'awake')
        values = wake_debrief.prefill(self.v, DAY)
        self.assertIsNone(values['cannabis-doses'])
        self.assertEqual(values['sleep-duration-hours'], 4.0)
        self.assertIsNone(values['sleep-time'])  # no Sleep tap that night

    def test_sleep_anchor_uses_walkback_step_target(self):
        store.point(self.v, ts(11, 10), 'awake')
        health = self.v / '60_Projects/health/PURSUIT.md'
        health.parent.mkdir(parents=True)
        health.write_text('---\ndomain: domain/biogenic/health\nwake-step-target: "11:00"\n'
                          'target-benchmark: Stable 08:30 wake anchor\n---\n', encoding='utf-8')
        self.assertTrue(wake_debrief.prefill(self.v, DAY)['sleep-anchor'])

    def test_sleep_tap_closes_an_open_work_start_without_credit(self):
        store.point(self.v, ts(8), 'awake')
        store.point(self.v, ts(22), 'hard_work_start')
        store.point(self.v, ts(23), 'sleep')
        store.point(self.v, ts(23, 30), 'done')
        points = store.snapshot(self.v)['point_events']
        self.assertEqual(day_evidence.off_pc_spans(points), [])



class ReadyTomorrowSignalTests(Base):
    def test_tap_is_a_positive_signal_for_the_next_waking_day_only(self):
        store.point(self.v, ts(8), 'awake')
        self.send('Ready tomorrow', ts(21, 40))
        store.point(self.v, ts(7, 30, NEXT), 'awake')
        packet = day_evidence.compile_evidence(self.v, DAY, NEXT, as_of=ts(9, day=NEXT))
        self.assertEqual(packet['body'][NEXT]['ready_for_day'], {'tapped_at': '21:40', 'from_day': DAY, 'taps': 1})
        self.assertNotIn('ready_for_day', packet['body'][DAY])

    def test_no_tap_is_unknown_not_a_negative(self):
        store.point(self.v, ts(8), 'awake')
        store.point(self.v, ts(7, 30, NEXT), 'awake')
        packet = day_evidence.compile_evidence(self.v, DAY, NEXT, as_of=ts(9, day=NEXT))
        self.assertNotIn('ready_for_day', packet['body'][NEXT])
        self.assertEqual(packet['body'][NEXT]['counts'], {})


class CareAndCountTapTests(Base):
    def note(self, body):
        path = self.v / f'40_Journal/{DAY}.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'---\n{body}---\n\n# Day\n', encoding='utf-8')
        return path

    def test_count_buttons_and_commands_record_points(self):
        store.point(self.v, ts(8), 'awake')
        for label, hour in (('Water', 9), ('Supplements', 10), ('Brush', 11), ('Skin care', 12), ('Push-ups', 13), ('Squats', 14)):
            self.send(label, ts(hour))
        self.assertIn('Logged Water at 15:00', self.send('water 15:00', ts(16)))
        self.send('skin care 22:30', ts(23))
        self.send('push-ups 17:00', ts(23))
        self.send('brushed my teeth', ts(23))  # prose without a time becomes a text note, not a brush tap
        kinds = [k for k, _ in self.kinds()]
        self.assertEqual(kinds, ['awake', 'water', 'supplements', 'brush', 'skin_care', 'pushup_set', 'squat_set',
                                 'water', 'pushup_set', 'skin_care', 'text_note'])
        body = day_evidence.compile_evidence(self.v, DAY, DAY, as_of=ts(23, 30))['body'][DAY]
        self.assertEqual(body['counts'], {'brush': 1, 'pushup_set': 2, 'skin_care': 2, 'squat_set': 1,
                                          'supplements': 1, 'water': 2})

    def test_prefill_writes_counts_and_true_care_flags_only(self):
        store.point(self.v, ts(8), 'awake')
        for hour in (9, 12, 15):
            store.point(self.v, ts(hour), 'water')
        store.point(self.v, ts(9), 'brush')
        store.point(self.v, ts(23), 'brush')
        store.point(self.v, ts(9), 'skin_care')
        store.point(self.v, ts(9, 5), 'skin_care')  # double tap, not a PM routine
        store.point(self.v, ts(18), 'pushup_set')
        values = wake_debrief.prefill(self.v, DAY)
        self.assertEqual(values['water-ml'], 1500)
        self.assertEqual(values['brushings'], 2)
        self.assertIs(values['oral-hygiene'], True)
        self.assertIsNone(values['skin-care'])      # two taps 5 min apart are one routine
        self.assertIsNone(values['supplements'])    # no tap is unknown, not false
        self.assertEqual(values['pushup-sets'], 1)
        self.assertIsNone(values['squat-sets'])
        path = self.note('habits:\n  oral-hygiene: null   # >= 2 Brush taps\n  skin-care: false\n'
                         'gear-5:\n  cannabis-doses: null\n')
        wake_debrief.write_prefill(self.v, DAY)
        text = path.read_text(encoding='utf-8')
        self.assertIn('oral-hygiene: true   # >= 2 Brush taps', text)
        self.assertIn('skin-care: false', text)     # an authored value is never overwritten
        self.assertIn('water-ml: 1500', text)
        self.assertIn('brushings: 2', text)
        self.assertNotIn('squat-sets', text)

    def test_supplements_tap_and_spaced_skin_care_set_flags(self):
        store.point(self.v, ts(8), 'awake')
        store.point(self.v, ts(13), 'supplements')
        store.point(self.v, ts(8, 30), 'skin_care')
        store.point(self.v, ts(1, 30, NEXT), 'skin_care')  # PM routine after midnight, same waking day
        values = wake_debrief.prefill(self.v, DAY)
        self.assertIs(values['supplements'], True)
        self.assertIs(values['skin-care'], True)


if __name__ == '__main__':
    unittest.main()
