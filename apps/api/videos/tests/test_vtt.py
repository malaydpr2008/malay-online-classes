"""Caption/transcript validation and parsing (research R11, FR-015, US2-3)."""

import pytest

from videos.vtt import VttError, parse_transcript, parse_vtt

GOOD = (
    "﻿WEBVTT\r\n\r\n00:00:01.000 --> 00:00:03.500 align:start\r\nHello <b>there</b>\r\n\r\n"
    "00:01:04.250 --> 00:01:05.000\r\nनमस्ते\r\n"
)


def test_parse_normalises_and_reads_cues():
    text, cues = parse_vtt(GOOD.encode())
    assert text.startswith("WEBVTT\n") and "\r" not in text
    assert cues == [
        {"start": 1.0, "end": 3.5, "text": "Hello there"},
        {"start": 64.25, "end": 65.0, "text": "नमस्ते"},
    ]


def test_hours_are_optional_and_long_videos_work():
    _, cues = parse_vtt(b"WEBVTT\n\n01:02:03.500 --> 01:02:04.000\nlate\n")
    assert cues[0]["start"] == 3723.5


@pytest.mark.parametrize(
    ("content", "message"),
    [
        (b"1\n00:00:01,000 --> 00:00:02,000\nSRT\n", "Line 1: a WebVTT file starts with"),
        (b"WEBVTT\n\n00:00:01 --> 00:00:02\nno millis\n", "Line 3: the cue time is not valid"),
        (b"WEBVTT\n\n00:00:05.000 --> 00:00:01.000\nback\n", "Line 3: a cue must end after"),
        (b"WEBVTT\n\nhello \xff\xfe\n", "Line 3: the file must be saved as UTF-8"),
        (b"WEBVTT\n\n", "The file has no cues"),
        (b"WEBVTT\n" + b"x" * (2 * 1024 * 1024), "larger than 2 MB"),
    ],
)
def test_errors_tell_the_editor_where(content, message):
    with pytest.raises(VttError, match=message):
        parse_vtt(content)


def test_transcripts_timed_or_plain():
    timed = parse_transcript(GOOD.encode(), "hi.vtt")
    assert timed["kind"] == "timed" and len(timed["cues"]) == 2
    plain = parse_transcript("नमस्ते दोस्तों।\n\nआज हम…".encode(), "hi.txt")
    assert plain == {"kind": "plain", "cues": [], "text": "नमस्ते दोस्तों।\n\nआज हम…",
                     "normalised": "नमस्ते दोस्तों।\n\nआज हम…"}  # fmt: skip
    with pytest.raises(VttError):
        parse_transcript(b"   ", "x.txt")
