"""What an event's messages say (slice 022, contracts/bot.md). Built from the event each time, in
its language and in India time, never typed."""

from __future__ import annotations

from datetime import datetime, timedelta
from html import escape
from typing import Any

from django.utils import timezone

from workspace.periods import KOLKATA

from . import markup, texts
from .models import Event, Post

Part = Post.Part
TAPPED = (Part.ANNOUNCEMENT, Part.REMINDER_1D, Part.REMINDER_1H)  # these carry the three buttons
LETTERS = {"g": "going", "m": "maybe", "n": "not_going"}

DAYS = {
    "en": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
    "hi": ("सोम", "मंगल", "बुध", "गुरु", "शुक्र", "शनि", "रवि"),
}
MONTHS = {
    "en": (
        "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
    ),
    "hi": (
        "जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर",
        "नवंबर", "दिसंबर",
    ),
}  # fmt: skip
ZONE = {"en": "India time", "hi": "भारतीय समय"}


def _day(moment: datetime, language: str) -> str:
    name, month = DAYS[language][moment.weekday()], MONTHS[language][moment.month - 1]
    return f"{name} {moment.day} {month} {moment.year}"


def _clock(moment: datetime, language: str) -> str:
    time = f"{moment.hour % 12 or 12}:{moment.minute:02d}"
    if language == "en":
        return f"{time} {'am' if moment.hour < 12 else 'pm'}"
    hour = moment.hour
    part = (
        "सुबह"
        if 4 <= hour < 12
        else "दोपहर"
        if 12 <= hour < 16
        else "शाम"
        if 16 <= hour < 20
        else "रात"
    )
    return f"{part} {time}"


def when(event: Event) -> str:
    """ "Sat 12 Dec 2026, 5:00 pm (India time)", with the end behind it; the end's day too if it
    is another."""
    language = event.language
    start = event.starts_at.astimezone(KOLKATA)
    said = f"{_day(start, language)}, {_clock(start, language)}"
    if event.ends_at:
        end = event.ends_at.astimezone(KOLKATA)
        other_day = f"{_day(end, language)}, " if end.date() != start.date() else ""
        said += f" – {other_day}{_clock(end, language)}"  # noqa: RUF001
    return f"{said} ({ZONE[language]})"


def _reminder(event: Event, part: str) -> str:
    """A late reminder (the server was off) must not say something wrong about the time."""
    now = timezone.now()
    if part == Part.REMINDER_1H and event.starts_at - now > timedelta(minutes=45):
        return "event_soon"
    starts = event.starts_at.astimezone(KOLKATA).date()
    today = now.astimezone(KOLKATA).date()
    return "event_tomorrow" if starts > today else "event_today"


def _heading(event: Event, part: str) -> str:
    if event.status == Event.Status.CANCELLED or part == Part.CANCELLED:
        return f"❌ {texts.text('event_cancelled', event.language)}"
    if part in (Part.CHANGED, Part.REMINDER_OLD):
        return f"✏️ {texts.text('event_changed', event.language)}"
    if part in (Part.REMINDER_1D, Part.REMINDER_1H):
        return f"⏰ {texts.text(_reminder(event, part), event.language)}"
    return ""


def text(event: Event, part: str) -> markup.Text:
    cancelled = event.status == Event.Status.CANCELLED or part == Part.CANCELLED
    facts = [f"🗓 {when(event)}"]
    if event.place and not cancelled:
        facts.append(f"📍 {event.place}")
    heading = _heading(event, part)
    top = [heading] if heading else []
    html = "\n".join(
        [*(escape(line, quote=False) for line in top)]
        + [f"<b>{escape(event.title, quote=False)}</b>"]
        + [escape(line, quote=False) for line in facts]
    )
    plain = "\n".join([*top, event.title, *facts])
    if part == Part.ANNOUNCEMENT and not cancelled:
        body = markup.convert(event.body)
        if body.plain:
            html, plain = f"{html}\n\n{body.html}", f"{plain}\n\n{body.plain}"
    return markup.Text(html, plain)


def numbers_on(event: Event, part: str, to: str = Post.To.CHATS) -> list[int] | None:
    """The numbers the buttons show; None where there are no such buttons."""
    if part not in TAPPED or to != Post.To.CHATS or event.status == Event.Status.CANCELLED:
        return None
    return event.numbers


def keyboard(event: Event, part: str, to: str = Post.To.CHATS) -> dict[str, Any] | None:
    rows: list[list[dict[str, Any]]] = []
    numbers = numbers_on(event, part, to)
    if numbers is not None:
        row = []
        for (letter, name), number in zip(LETTERS.items(), numbers, strict=True):
            label = texts.button(name, event.language)
            row.append(
                {
                    "text": f"{label} · {number}" if number else label,
                    "callback_data": f"e:{event.pk}:{letter}",
                }
            )
        rows.append(row)
    cancelled = event.status == Event.Status.CANCELLED or part == Part.CANCELLED
    if event.link and not cancelled:
        rows.append([{"text": texts.button("event_link", event.language), "url": event.link}])
    return {"inline_keyboard": rows} if rows else None
