"""Caption and transcript files (research R11, FR-015).

WebVTT is validated strictly enough to give editors a line number (webvtt-py alone skips bad cues
silently), normalised to UTF-8 with LF line ends, and parsed into cues for transcripts.
"""

from __future__ import annotations

import re
from typing import Any, TypedDict

import webvtt

MAX_BYTES = 2 * 1024 * 1024
TIMING = re.compile(
    r"^(?P<start>(?:\d{2,}:)?\d{2}:\d{2}\.\d{3})\s+-->\s+(?P<end>(?:\d{2,}:)?\d{2}:\d{2}\.\d{3})(?:\s.*)?$"
)
TAG = re.compile(r"<[^>]+>")


class VttError(ValueError):
    pass


class Cue(TypedDict):
    start: float
    end: float
    text: str


def seconds(stamp: str) -> float:
    parts = stamp.split(":")
    total = 0.0
    for part in parts:
        total = total * 60 + float(part)
    return round(total, 3)


def decode(data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise VttError("The file is larger than 2 MB.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        line = data[: exc.start].count(b"\n") + 1
        raise VttError(f"Line {line}: the file must be saved as UTF-8.") from exc
    return text.replace("\r\n", "\n").replace("\r", "\n")


def parse_vtt(data: bytes) -> tuple[str, list[Cue]]:
    """Normalised WebVTT text and its cues; raises VttError with a line number."""
    text = decode(data)
    lines = text.split("\n")
    if not lines or not lines[0].startswith("WEBVTT"):
        raise VttError("Line 1: a WebVTT file starts with “WEBVTT”.")
    for number, line in enumerate(lines, start=1):
        if "-->" in line:
            match = TIMING.match(line.strip())
            if not match:
                raise VttError(f"Line {number}: the cue time is not valid (00:00:01.000 --> …).")
            if seconds(match["end"]) <= seconds(match["start"]):
                raise VttError(f"Line {number}: a cue must end after it starts.")
    try:
        parsed = webvtt.from_string(text)
    except Exception as exc:  # webvtt-py raises its own MalformedFileError / others
        raise VttError("The file is not valid WebVTT.") from exc
    cues: list[Cue] = [
        {"start": seconds(c.start), "end": seconds(c.end),
         "text": TAG.sub("", c.text).strip()}
        for c in parsed.captions
    ]  # fmt: skip
    if not cues:
        raise VttError("The file has no cues.")
    return text, cues


def parse_transcript(data: bytes, filename: str) -> dict[str, Any]:
    """A transcript is timed (WebVTT) or plain text (.txt)."""
    if filename.lower().endswith(".vtt"):
        text, cues = parse_vtt(data)
        return {"kind": "timed", "cues": cues, "text": "", "normalised": text}
    text = decode(data).strip()
    if not text:
        raise VttError("The transcript is empty.")
    return {"kind": "plain", "cues": [], "text": text, "normalised": text}
