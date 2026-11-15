"""Reporting periods: whole days in Indian time, ending now (015 data-model.md)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.utils import timezone

KOLKATA = ZoneInfo("Asia/Kolkata")
DAYS = (7, 30, 90)
DEFAULT = 30
ALL = "all"


@dataclass(frozen=True)
class Period:
    """`[start, end)`; `start` is None for all time. `days` is None for all time."""

    days: int | None
    start: datetime | None
    end: datetime

    @property
    def key(self) -> str:
        return str(self.days) if self.days else ALL

    @property
    def label(self) -> str:
        return f"Last {self.days} days" if self.days else "All time"

    def previous(self) -> Period | None:
        """The period of the same length immediately before this one (none for all time)."""
        if self.days is None or self.start is None:
            return None
        return Period(self.days, self.start - timedelta(days=self.days), self.start)


def period(days: int | None, now: datetime | None = None) -> Period:
    """Today so far plus the `days - 1` Indian days before it; `None` means all time."""
    now = now or timezone.now()
    if days is None:
        return Period(None, None, now)
    today = now.astimezone(KOLKATA).date()
    start = datetime.combine(today - timedelta(days=days - 1), time.min, tzinfo=KOLKATA)
    return Period(days, start, now)


def clean_key(value: object, *, allow_all: bool = False) -> str | None:
    """A query or stored value → "7", "30", "90" (or "all" when allowed); None when it is not one"""
    text = str(value) if value is not None else ""
    if allow_all and text == ALL:
        return ALL
    return text if text in {str(days) for days in DAYS} else None


def from_key(key: str, now: datetime | None = None) -> Period:
    return period(None if key == ALL else int(key), now)
