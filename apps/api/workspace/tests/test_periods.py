"""Reporting periods are whole Indian days (spec: Period; edge case "Day boundaries")."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from workspace import periods

KOLKATA = ZoneInfo("Asia/Kolkata")


def test_seven_days_is_today_so_far_plus_six_indian_days():
    now = datetime(2026, 11, 15, 10, 0, tzinfo=KOLKATA)
    period = periods.period(7, now)
    assert period.start == datetime(2026, 11, 9, 0, 0, tzinfo=KOLKATA)
    assert period.end == now
    assert period.key == "7" and period.label == "Last 7 days"


def test_half_past_midnight_in_india_belongs_to_that_indian_day():
    # 00:30 on 15 Nov in India is still 14 Nov in UTC: it must count as "today"
    now = datetime(2026, 11, 14, 19, 0, tzinfo=UTC)  # 00:30 IST on the 15th
    period = periods.period(7, now)
    assert period.start is not None
    assert period.start.astimezone(KOLKATA) == datetime(2026, 11, 9, 0, 0, tzinfo=KOLKATA)
    event = datetime(2026, 11, 8, 18, 45, tzinfo=UTC)  # 00:15 IST on the 9th: inside
    assert period.start <= event < period.end
    before = datetime(2026, 11, 8, 18, 15, tzinfo=UTC)  # 23:45 IST on the 8th: outside
    assert before < period.start


def test_previous_period_has_the_same_length_and_touches_this_one():
    period = periods.period(30, datetime(2026, 11, 15, 10, 0, tzinfo=KOLKATA))
    previous = period.previous()
    assert previous is not None and previous.start is not None
    assert previous.end == period.start
    assert (previous.end - previous.start).days == 30


def test_all_time_has_no_start_and_no_previous():
    period = periods.period(None)
    assert period.start is None and period.previous() is None
    assert period.key == "all" and period.label == "All time"


@pytest.mark.parametrize(
    ("value", "allow_all", "expected"),
    [
        ("7", False, "7"),
        ("30", False, "30"),
        ("90", True, "90"),
        (30, False, "30"),
        ("all", True, "all"),
        ("all", False, None),
        ("14", False, None),
        ("", False, None),
        (None, False, None),
        (True, False, None),
        ("7; drop", False, None),
    ],
)
def test_only_known_periods_are_accepted(value, allow_all, expected):
    assert periods.clean_key(value, allow_all=allow_all) == expected


def test_from_key():
    assert periods.from_key("90").days == 90
    assert periods.from_key("all").days is None
