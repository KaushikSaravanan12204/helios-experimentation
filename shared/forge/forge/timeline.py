from __future__ import annotations

import random
from datetime import date, datetime, timedelta, timezone

_HOUR_WEIGHTS = (
    0.3, 0.2, 0.15, 0.12, 0.12, 0.18,
    0.35, 0.6, 0.9, 1.1, 1.25, 1.3,
    1.35, 1.3, 1.2, 1.15, 1.2, 1.4,
    1.6, 1.7, 1.55, 1.2, 0.8, 0.5,
)

_DOW_WEIGHTS = (1.0, 0.98, 1.0, 1.05, 1.18, 1.35, 1.22)


def _span_days(start: date, end: date) -> int:
    return (end - start).days


def sample_instant(rng: random.Random, start: date, end: date) -> datetime:
    total = _span_days(start, end)
    day_weights = [_DOW_WEIGHTS[(start + timedelta(days=offset)).weekday()] for offset in range(total + 1)]
    offset = rng.choices(range(total + 1), weights=day_weights, k=1)[0]
    hour = rng.choices(range(24), weights=_HOUR_WEIGHTS, k=1)[0]
    chosen = datetime(start.year, start.month, start.day, tzinfo=timezone.utc) + timedelta(
        days=offset, hours=hour, minutes=rng.randint(0, 59), seconds=rng.randint(0, 59)
    )
    return chosen


def instant_after(rng: random.Random, anchor: datetime, end: date, max_days: int = 14) -> datetime:
    boundary = datetime(end.year, end.month, end.day, 23, 59, 59, tzinfo=timezone.utc)
    horizon = min(boundary, anchor + timedelta(days=max_days))
    if horizon <= anchor:
        return anchor + timedelta(seconds=rng.randint(30, 600))
    delta_seconds = int((horizon - anchor).total_seconds())
    return anchor + timedelta(seconds=rng.randint(1, max(2, delta_seconds)))


def iso(instant: datetime) -> str:
    return instant.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def add_seconds(instant: datetime, seconds: int) -> datetime:
    return instant + timedelta(seconds=seconds)
