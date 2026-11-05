"""The public form of a name (FR-011, clarification 2026-11-05)."""

import pytest

from engagement.names import short_name


@pytest.mark.parametrize(
    ("full", "expected"),
    [
        ("Priya Sharma", "Priya S."),
        ("Priya Kumari Sharma", "Priya S."),
        ("  Priya   Sharma  ", "Priya S."),
        ("Priya", "Priya"),
        ("", None),
        ("   ", None),
        ("प्रिया शर्मा", "प्रिया श."),
        ("राम श्रीवास्तव", "राम श."),
        ("अनु की", "अनु की."),
        ("Ana Óscar", "Ana Ó."),
    ],
)
def test_short_name(full, expected):
    assert short_name(full) == expected
