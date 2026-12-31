"""Eastern Time helpers for refresh audit logs."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")


def now_et(when: datetime | None = None) -> datetime:
    stamp = when or datetime.now(ET)
    if stamp.tzinfo is None:
        return stamp.replace(tzinfo=ET)
    return stamp.astimezone(ET)


def format_et(when: datetime | None = None) -> str:
    return now_et(when).strftime("%Y-%m-%d %H:%M ET")


def stamp_et(when: datetime | None = None) -> str:
    return now_et(when).strftime("%Y%m%dT%H%M%S")
