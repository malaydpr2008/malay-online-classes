"""022 FR-004, FR-005: an event's words, in its language and in India time (contracts/bot.md)."""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from telegram import event_text
from telegram.models import Event

NOW = datetime(2026, 12, 11, 6, 0, tzinfo=UTC)  # 11:30 in India


@pytest.fixture(autouse=True)
def _clock(monkeypatch):
    monkeypatch.setattr(event_text.timezone, "now", lambda: NOW)


def event(**fields) -> Event:
    values = {
        "pk": 7,
        "title": "Maths & more <b>",
        "starts_at": datetime(2026, 12, 12, 11, 30, tzinfo=UTC),
        "place": "Our centre",
        "status": "announced",
    }
    return Event(**{**values, **fields})


def test_the_announcement():
    found = event_text.text(event(body="<p>Bring <b>questions</b></p>"), "announcement")
    assert found.html == (
        "<b>Maths &amp; more &lt;b&gt;</b>\n"
        "🗓 Sat 12 Dec 2026, 5:00 pm (India time)\n"
        "📍 Our centre\n\n"
        "Bring <b>questions</b>"
    )
    assert found.plain.startswith("Maths & more <b>\n🗓 Sat 12 Dec")


@pytest.mark.parametrize(
    ("language", "hours", "words"),
    [
        ("en", 1.5, "Sat 12 Dec 2026, 5:00 pm – 6:30 pm (India time)"),  # noqa: RUF001
        ("en", 8, "Sat 12 Dec 2026, 5:00 pm – Sun 13 Dec 2026, 1:00 am (India time)"),  # noqa: RUF001
        ("hi", 1.5, "शनि 12 दिसंबर 2026, शाम 5:00 – शाम 6:30 (भारतीय समय)"),  # noqa: RUF001
    ],
)
def test_when(language, hours, words):
    it = event(language=language)
    it.ends_at = it.starts_at + timedelta(hours=hours)
    assert event_text.when(it) == words


@pytest.mark.parametrize(
    ("hour", "words"),
    [(0, "12:30 am"), (9, "9:30 am"), (12, "12:30 pm"), (23, "11:30 pm")],
)
def test_the_clock(hour, words):
    moment = datetime(2026, 12, 12, hour, 30, tzinfo=UTC)
    assert event_text._clock(moment, "en") == words


def test_hindi_parts_of_the_day():
    said = [
        event_text._clock(datetime(2026, 1, 1, hour, tzinfo=UTC), "hi")
        for hour in (3, 7, 13, 18, 21)
    ]
    assert said == ["रात 3:00", "सुबह 7:00", "दोपहर 1:00", "शाम 6:00", "रात 9:00"]


def test_reminders_say_nothing_wrong_when_they_are_late():
    def first_line(part: str, hours: float) -> str:
        it = event(starts_at=NOW + timedelta(hours=hours), body="<p>Long text</p>")
        return event_text.text(it, part).plain.split("\n")[0]

    assert first_line("reminder_1d", 24) == "⏰ Reminder: tomorrow"
    assert first_line("reminder_1d", 5) == "⏰ Reminder: today"
    assert first_line("reminder_1h", 0.98) == "⏰ Starting in one hour"
    assert first_line("reminder_1h", 0.3) == "⏰ Reminder: today"
    assert "Long text" not in event_text.text(event(body="<p>Long text</p>"), "reminder_1d").plain


def test_the_buttons_show_how_many():
    it = event(going=12, not_going=1, link="https://example.com/m")
    shown: Any = event_text.keyboard(it, "announcement")
    rows = shown["inline_keyboard"]
    assert [button["text"] for button in rows[0]] == ["✅ Going · 12", "🤔 Maybe", "❌ Can't · 1"]
    assert [button["callback_data"] for button in rows[0]] == ["e:7:g", "e:7:m", "e:7:n"]
    assert rows[1] == [{"text": "Open the link", "url": "https://example.com/m"}]
    # to people themselves: no numbers that nobody could keep up to date
    assert event_text.keyboard(it, "reminder_1h", "members") == {"inline_keyboard": rows[1:]}


def test_a_cancelled_event_says_so_and_has_no_buttons():
    it = event(status="cancelled", link="https://example.com/m", body="<p>Text</p>")
    said = event_text.text(it, "announcement").plain
    assert said.startswith("❌ Cancelled\nMaths") and "Text" not in said
    assert event_text.keyboard(it, "announcement") is None
    hindi = event_text.text(event(language="hi"), "cancelled").plain
    assert hindi.startswith("❌ रद्द") and event_text.keyboard(it, "cancelled") is None


def test_a_change_names_the_new_facts():
    said = event_text.text(event(), "changed").plain
    assert said.startswith("✏️ Changed\n") and "5:00 pm" in said and "Our centre" in said
