"""Chapter markers pasted as text, e.g. a YouTube description list (research R10, FR-014).

Accepts `MM:SS`, `M:SS`, `H:MM:SS`, optionally in `[ ]`/`( )`, then a hyphen or dash, `|`, `:` or
whitespace and a label. Returns sorted markers or one error per bad line (nothing is saved then).
"""

from __future__ import annotations

import re
from typing import TypedDict

LABEL_MAX = 120
LINE = re.compile(
    r"^\s*[\[(]?(?P<time>\d{1,2}(?::\d{1,2}){1,2})[\])]?\s*(?:[-–—|:]\s*)?(?P<label>.*?)\s*$"  # noqa: RUF001
)


class Marker(TypedDict):
    time: int
    label: str


def clock(seconds: float) -> str:
    total = int(seconds)
    hours, rest = divmod(total, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


def _seconds(text: str) -> int | None:
    parts = [int(p) for p in text.split(":")]
    if any(p >= 60 for p in parts[1:]):
        return None
    total = 0
    for part in parts:
        total = total * 60 + part
    return total


def parse(text: str, duration: float | None) -> tuple[list[Marker], list[str]]:
    markers: list[Marker] = []
    errors: list[str] = []
    seen: set[int] = set()
    for number, raw in enumerate(text.splitlines(), start=1):
        if not raw.strip():
            continue
        match = LINE.match(raw)
        if not match:
            errors.append(f"line {number}: start with a time, e.g. 02:15 Definitions")
            continue
        seconds = _seconds(match["time"])
        label = match["label"]
        if seconds is None:
            errors.append(f"line {number}: {match['time']} is not a valid time")
        elif not label:
            errors.append(f"line {number}: add a label after the time")
        elif len(label) > LABEL_MAX:
            errors.append(f"line {number}: labels can be at most {LABEL_MAX} characters")
        elif seconds in seen:
            errors.append(f"line {number}: two markers at {clock(seconds)}")
        elif duration is not None and seconds >= duration:
            errors.append(
                f"line {number}: {match['time']} is after the end of the video ({clock(duration)})"
            )
        else:
            seen.add(seconds)
            markers.append({"time": seconds, "label": label})
    markers.sort(key=lambda marker: marker["time"])
    return markers, errors


def to_text(markers: list[Marker]) -> str:
    """The editable text form of saved markers (pre-fills the paste box)."""
    return "\n".join(f"{clock(m['time'])} {m['label']}" for m in markers)
