"""Telegram transport (IPv4 first, short connect timeout), maintenance retry pacing, and log timestamps."""
from __future__ import annotations

import contextlib
import io
import json
import re
import socket
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1]
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import pulse_daemon as daemon
import pulse_telegram as telegram

V6 = (socket.AF_INET6, socket.SOCK_STREAM, 6, '', ('2001:db8::9', 443, 0, 0))
V4 = (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('192.0.2.10', 443))


class FakeSocket:
    def __init__(self, log, fail):
        self.log, self.fail, self.timeouts, self.closed = log, fail, [], False

    def settimeout(self, value):
        self.timeouts.append(value)

    def bind(self, address):
        pass

    def connect(self, sockaddr):
        self.log.append(sockaddr[0])
        if sockaddr[0] in self.fail:
            raise TimeoutError('timed out')

    def close(self):
        self.closed = True


class ConnectIPv4FirstTests(unittest.TestCase):
    def connect(self, fail):
        log, made = [], []
        def make(family, kind, proto):
            made.append(FakeSocket(log, fail))
            return made[-1]
        with patch('socket.getaddrinfo', return_value=[V6, V4]), patch('socket.socket', side_effect=make):
            try:
                sock = telegram.connect_ipv4_first(('api.telegram.org', 443), 40)
            except OSError as error:
                sock = error
        return sock, log, made

    def test_ipv4_is_tried_before_the_ipv6_address_getaddrinfo_lists_first(self):
        sock, log, made = self.connect(fail=set())
        self.assertEqual(log, ['192.0.2.10'])
        # Short timeout for the handshake, then the read timeout for the long poll.
        self.assertEqual(sock.timeouts, [telegram.CONNECT_TIMEOUT, 40])

    def test_a_blackholed_address_costs_the_connect_timeout_then_falls_back(self):
        sock, log, made = self.connect(fail={'192.0.2.10'})
        self.assertEqual(log, ['192.0.2.10', '2001:db8::9'])
        self.assertTrue(made[0].closed)
        self.assertEqual(made[0].timeouts, [telegram.CONNECT_TIMEOUT])
        self.assertEqual(sock.timeouts, [telegram.CONNECT_TIMEOUT, 40])

    def test_the_last_error_is_raised_when_every_address_fails(self):
        error, log, made = self.connect(fail={'192.0.2.10', '2001:db8::9'})
        self.assertIsInstance(error, TimeoutError)
        self.assertTrue(all(s.closed for s in made))

    def test_connect_timeout_is_far_below_the_read_timeout(self):
        self.assertLess(telegram.CONNECT_TIMEOUT, 10)
        self.assertGreater(telegram.READ_TIMEOUT, 25)  # getUpdates holds up to 25 s

    def test_real_loopback_connection_keeps_the_read_timeout(self):
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.bind(('127.0.0.1', 0))
        server.listen(1)
        try:
            sock = telegram.connect_ipv4_first(('127.0.0.1', server.getsockname()[1]), 7)
            try:
                self.assertEqual(sock.family, socket.AF_INET)
                self.assertEqual(sock.gettimeout(), 7)
            finally:
                sock.close()
        finally:
            server.close()


class TransportWiringTests(unittest.TestCase):
    def test_https_connections_use_the_ipv4_first_connector(self):
        connection = telegram.IPv4FirstHTTPSConnection('api.telegram.org')
        self.assertIs(connection._create_connection, telegram.connect_ipv4_first)

    def test_opener_replaces_the_default_https_handler(self):
        https = [h for h in telegram.OPENER.handlers if isinstance(h, urllib.request.HTTPSHandler)]
        self.assertEqual([type(h) for h in https], [telegram.IPv4FirstHTTPSHandler])

    def test_call_goes_through_the_opener_with_the_read_timeout(self):
        seen = {}
        class Opener:
            def open(self, request, timeout):
                seen['url'], seen['timeout'] = request.full_url, timeout
                return contextlib.nullcontext(io.BytesIO(json.dumps({'ok': True, 'result': [1]}).encode()))
        with patch.object(telegram, 'OPENER', Opener()):
            self.assertEqual(telegram.HTTPTransport('T').call('getUpdates', {}), [1])
        self.assertEqual(seen, {'url': 'https://api.telegram.org/botT/getUpdates', 'timeout': telegram.READ_TIMEOUT})


class RetryPacingTests(unittest.TestCase):
    def test_network_errors_back_off_from_two_seconds_to_thirty(self):
        self.assertEqual([daemon.retry_delay(TimeoutError(), n) for n in range(1, 7)], [2, 4, 8, 16, 30, 30])
        self.assertEqual(daemon.retry_delay(ConnectionResetError(), 1), 2)
        self.assertEqual(daemon.retry_delay(telegram.TelegramError('Bad Gateway', 502), 1), 2)

    def test_non_network_errors_keep_the_thirty_second_wait(self):
        self.assertEqual(daemon.retry_delay(telegram.TelegramError('Unauthorized', 401), 1), 30)
        self.assertEqual(daemon.retry_delay(ValueError(), 1), 30)

    def test_maintenance_waits_by_error_kind_and_resets_after_a_success(self):
        class Stop:
            def __init__(self):
                self.done, self.waits = False, []
            def is_set(self):
                return self.done
            def wait(self, seconds):
                self.waits.append(seconds)
        stop = Stop()
        outcomes = [TimeoutError(), TimeoutError(), None, telegram.TelegramError('Unauthorized', 401)]
        class Bot:
            def controls(self):
                pass
            def poll(self):
                if not outcomes:
                    stop.done = True
                    return
                outcome = outcomes.pop(0)
                if outcome is not None:
                    raise outcome
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            daemon.maintenance(Path('/nonexistent'), {}, Bot(), stop, threading.Event())
        self.assertEqual(stop.waits, [2, 4, 30])
        self.assertIn('Pulse maintenance unavailable: TimeoutError; retry in 2s', err.getvalue())


class LogTimestampTests(unittest.TestCase):
    def test_every_log_line_starts_with_local_date_and_time(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'pulse.log'
            stream = daemon.RotatingStream(path)
            stream.write('Pulse maintenance unavailable: TimeoutError\nsecond')
            stream.close()
            lines = path.read_text().splitlines()
        self.assertEqual(len(lines), 2)
        for line, text in zip(lines, ('Pulse maintenance unavailable: TimeoutError', 'second')):
            self.assertRegex(line, r'^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d ' + re.escape(text) + '$')


if __name__ == '__main__':
    unittest.main()
