"""The name others see on a comment (FR-011, research R6): "Priya S.", never the full name."""

from __future__ import annotations

import unicodedata

VIRAMA = "्"


def _initial(word: str) -> str:
    """One letter with its combining marks: श्री → श, Śarma → Ś. A virama only joins letters."""
    letter = word[0]
    for char in word[1:]:
        if unicodedata.category(char)[0] != "M":
            break
        if char != VIRAMA:
            letter += char
    return letter


def short_name(full_name: str) -> str | None:
    words = full_name.split()
    if not words:
        return None
    if len(words) == 1:
        return words[0]
    return f"{words[0]} {_initial(words[-1])}."
