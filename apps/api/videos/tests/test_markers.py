"""Markers paste-parser (research R10, US2-2, FR-014)."""

import pytest

from videos.markers import parse


def test_youtube_style_list():
    text = "00:00 Introduction\n02:15 - Definitions\n[10:40] Worked example\n1:02:00 | Summary"
    markers, errors = parse(text, duration=4000)
    assert errors == []
    assert markers == [
        {"time": 0, "label": "Introduction"},
        {"time": 135, "label": "Definitions"},
        {"time": 640, "label": "Worked example"},
        {"time": 3720, "label": "Summary"},
    ]


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("0:00 Intro", (0, "Intro")),
        ("0:00:05 Intro", (5, "Intro")),
        ("1:05\tTabbed label", (65, "Tabbed label")),
        ("12:30 \u2013 En dash", (750, "En dash")),
        ("(3:00) Brackets", (180, "Brackets")),
        ("  4:00   spaced   label  ", (240, "spaced   label")),
        ("5:00: colon after time", (300, "colon after time")),
    ],
)
def test_accepted_line_formats(line, expected):
    markers, errors = parse(line, duration=None)
    assert errors == [] and (markers[0]["time"], markers[0]["label"]) == expected


def test_crlf_blank_lines_and_sorting():
    markers, errors = parse("\r\n05:00 Second\r\n\r\n00:30 First\r\n", duration=600)
    assert errors == [] and [m["time"] for m in markers] == [30, 300]


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("Intro without time", "line 1: start with a time"),
        ("00:75 Bad seconds", "line 1: 00:75 is not a valid time"),
        ("01:00", "line 1: add a label after the time"),
        ("00:00 A\n00:00 B", "line 2: two markers at 0:00"),
        ("00:00 A\n20:00 Too late", "line 2: 20:00 is after the end of the video (10:00)"),
    ],
)
def test_errors_name_the_line(text, message):
    _, errors = parse(text, duration=600)
    assert any(error.startswith(message) for error in errors), errors


def test_label_length_is_limited():
    _, errors = parse("00:00 " + "x" * 121, duration=None)
    assert errors == ["line 1: labels can be at most 120 characters"]


def test_empty_text_clears_markers():
    assert parse("  \n ", duration=10) == ([], [])
