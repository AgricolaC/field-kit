#!/usr/bin/env python3
"""
FSRS scheduling under a fixed exam horizon.

PRD docs/prd/gre-adaptive-prep-kit.md section 5.4. Standard FSRS grows stability
without bound, which schedules reviews after test day where they are worthless.
Intervals are therefore clamped to half the remaining horizon, so the operator
always gets at least one more pass at an item before the exam.
"""

import datetime
import math
from typing import Union

from srs.fsrs import FSRS

EXAM_DATE = datetime.date(2026, 10, 31)
MIN_INTERVAL_DAYS = 1
HORIZON_FRACTION = 0.5

_ENGINE = FSRS()

__all__ = [
    "EXAM_DATE",
    "MIN_INTERVAL_DAYS",
    "HORIZON_FRACTION",
    "days_to_exam",
    "clamp_interval",
    "next_review_date",
]


def _to_date(d: Union[datetime.date, datetime.datetime]) -> datetime.date:
    if isinstance(d, datetime.datetime):
        return d.date()
    if isinstance(d, datetime.date):
        return d
    raise TypeError("expected datetime.date or datetime.datetime, got %r" % (type(d).__name__,))


def days_to_exam(today: Union[datetime.date, datetime.datetime],
                 exam: Union[datetime.date, datetime.datetime] = EXAM_DATE) -> int:
    """Whole days remaining. Zero once the exam is reached or past."""
    d_today = _to_date(today)
    d_exam = _to_date(exam)
    return max((d_exam - d_today).days, 0)


def clamp_interval(raw_interval: int,
                   today: Union[datetime.date, datetime.datetime],
                   exam: Union[datetime.date, datetime.datetime] = EXAM_DATE) -> int:
    """Clamp an FSRS interval so the review lands on or before test day.

    When today >= exam, the exam horizon is reached or passed, so the clamp
    deactivates and standard FSRS intervals pass through unclamped.
    """
    d_today = _to_date(today)
    d_exam = _to_date(exam)
    if d_today >= d_exam:
        return max(MIN_INTERVAL_DAYS, int(raw_interval))
    remaining = (d_exam - d_today).days
    ceiling = max(MIN_INTERVAL_DAYS, int(remaining * HORIZON_FRACTION))
    return max(MIN_INTERVAL_DAYS, min(int(raw_interval), ceiling))


def next_review_date(stability: float,
                     today: Union[datetime.date, datetime.datetime],
                     exam: Union[datetime.date, datetime.datetime] = EXAM_DATE) -> Union[datetime.date, datetime.datetime]:
    """Clamped due date for an item at the given stability.

    Preserves the caller's input type and timezone: if `today` is a datetime,
    returns a datetime with identical time and timezone offset.
    """
    if not math.isfinite(stability) or stability <= 0.0:
        raise ValueError("stability %r must be a positive finite real number" % (stability,))
    d_today = _to_date(today)
    d_exam = _to_date(exam)
    raw = _ENGINE.next_interval(stability)
    clamped = clamp_interval(raw, d_today, d_exam)
    return today + datetime.timedelta(days=clamped)
