"""telemetry_port.py —— The one place core modules reach the telemetry engine.

A template vault ships the core engine without the personal pulse and
biometrics modules (projection.TELEMETRY_SYNC_FILES). Core modules call this
port instead of importing those modules. With telemetry installed it delegates
unchanged; without it, day attribution falls back to the calendar day and
telemetry-only features raise TelemetryUnavailable.

Presence is a file check beside this port, never a caught ImportError: a
telemetry module that is installed but broken still fails loudly.
"""

import contextlib
import datetime as dt
import importlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

# The importable .py modules of projection.TELEMETRY_SYNC_FILES; the vault copy
# has no projection.py, so tests/test_telemetry_port.py holds the two equal.
MODULES = ('pulse_store', 'pulse_sources', 'pulse_telegram', 'pulse_daemon', 'day_evidence',
           'wake_debrief', 'ingest_biometrics', 'telemetry_sync')

# Longest a Waking Day may run past its start (pulse_store.MAX_SESSION_SECONDS).
MAX_SESSION_SECONDS = 30 * 3600


class TelemetryUnavailable(RuntimeError):
    """A telemetry feature was asked for in a vault that does not install it."""


def _installed(module):
    return (HERE / f'{module}.py').is_file()


def available():
    """True when every telemetry module is present beside the port."""
    return all(_installed(m) for m in MODULES)


def require(feature):
    """Import the telemetry module `feature`, or raise TelemetryUnavailable."""
    if feature not in MODULES:
        raise ValueError(f'{feature!r} is not a telemetry module')
    if not available():
        raise TelemetryUnavailable(f'{feature} is not installed in this vault (the telemetry engine is optional)')
    return importlib.import_module(feature)


def waking_day(vault, timestamp):
    """Waking Day owning `timestamp`; the calendar day without telemetry."""
    if not available():
        return dt.date.fromtimestamp(timestamp).isoformat()
    return require('pulse_store').waking_day(vault, timestamp)


@contextlib.contextmanager
def day_resolver(vault):
    """`timestamp -> Waking Day` for batch attribution; the calendar day without telemetry."""
    if not available():
        yield lambda timestamp: dt.date.fromtimestamp(timestamp).isoformat()
        return
    with require('pulse_store').day_resolver(vault) as owner:
        yield owner


def compile_evidence(vault, start, end, **kw):
    """day_evidence.compile_evidence, or TelemetryUnavailable."""
    return require('day_evidence').compile_evidence(vault, start, end, **kw)
