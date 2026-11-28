"""telemetry_port.py —— The one place core modules reach the telemetry engine.

A template vault ships the core engine without the personal pulse and
biometrics modules (projection.TELEMETRY_SYNC_FILES). Core modules call this
port instead of importing those modules. With telemetry installed it delegates
unchanged; without it, day attribution falls back to the calendar day and
telemetry-only features raise TelemetryUnavailable.

Presence is a file check beside this port, never a caught ImportError: a
telemetry module that is installed but broken still fails loudly. An install is
all of MODULES or none of them. Some present and some missing raises
PartialTelemetryInstall from every entry point, so a vault that lost one file
never silently drops to calendar days. The plist and tests/test_telemetry.py
are not imported at runtime, so they do not count.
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
           'wake_debrief', 'ingest_biometrics', 'biometrics_nights', 'telemetry_sync')

# Longest a Waking Day may run past its start (pulse_store.MAX_SESSION_SECONDS).
MAX_SESSION_SECONDS = 30 * 3600


class TelemetryUnavailable(RuntimeError):
    """A telemetry feature was asked for in a vault that does not install it."""


class PartialTelemetryInstall(RuntimeError):
    """Some telemetry modules are present and some are missing: a broken install.

    Deliberately not a TelemetryUnavailable, so no caller's fallback handles it.
    """


def available():
    """True when every telemetry module is present beside the port, False when none is.

    Raises PartialTelemetryInstall, naming the missing files, for anything in between.
    """
    missing = [f'{m}.py' for m in MODULES if not (HERE / f'{m}.py').is_file()]
    if missing and len(missing) < len(MODULES):
        raise PartialTelemetryInstall(
            f'telemetry engine is partly installed in {HERE}; missing {", ".join(missing)}. '
            'Resync the vault scripts (bin/sync-vault-scripts) or remove the telemetry modules.')
    return not missing


def require(feature):
    """Import the telemetry module `feature`, or raise TelemetryUnavailable."""
    if feature not in MODULES:
        raise LookupError(f'{feature!r} is not a telemetry module')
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


def night_metrics(vault, day):
    """Main sleep and night physiology for Waking Day `day` (biometrics_nights), or TelemetryUnavailable."""
    return require('biometrics_nights').night_metrics(vault, day)


def activity_available(vault):
    """True when telemetry modules are installed and activity.sqlite exists for `vault`."""
    if not available():
        return False
    return require('pulse_store').db_path(vault).is_file()


def container_actuals_window(vault, dates, *, as_of=None):
    """Per-day span-derived container actuals across `dates`, or {} when unavailable."""
    if not activity_available(vault):
        return {}
    return require('day_evidence').container_actuals_window(vault, dates, as_of=as_of)


def record_point(vault, timestamp, kind, *, source='dashboard', payload=None, external_key=None):
    """Record a Pulse Point Event when personal telemetry and activity.sqlite exist.

    Never initializes a missing activity store and degrades cleanly when telemetry
    is not installed in a template vault.
    """
    if not available():
        return {'recorded': False, 'reason': 'telemetry_unavailable'}
    ps = require('pulse_store')
    if not ps.db_path(vault).is_file():
        return {'recorded': False, 'reason': 'activity_store_missing'}
    day = ps.point(
        vault,
        int(timestamp),
        kind,
        source=source,
        payload=payload,
        external_key=external_key,
    )
    return {'recorded': True, 'waking_day': day}
