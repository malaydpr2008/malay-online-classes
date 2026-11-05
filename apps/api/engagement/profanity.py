"""Listed-word matching (FR-016, research R10). Pure functions, no models: `cms.models` uses
`starter_words` as a field default, and tests run the matcher without a database.

Whole words only, so "class" and "assess" are safe. Python's \\w splits Devanagari words at their
combining vowel signs, so words are found by Unicode category instead."""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from pathlib import Path

STARTER_FILE = Path(__file__).parent / "data" / "starter_words.txt"
# Invisible characters people use to split a word, and Hindi's nukta (ड़ and ड count as one letter).
IGNORED = dict.fromkeys(map(ord, "​‌‍⁠﻿़"))
SUBSTITUTIONS = str.maketrans({"@": "a", "0": "o", "1": "i", "3": "e", "$": "s"})
REPEATS = re.compile(r"(.)\1{2,}", re.DOTALL)
LATIN = re.compile(r"[a-z]")


def starter_words() -> str:
    return STARTER_FILE.read_text(encoding="utf-8")


def _is_word_char(char: str) -> bool:
    return unicodedata.category(char)[0] in "LMN"


def _parts(chunk: str) -> list[str]:
    """Split on symbols; "well,done" → ["well", "done"]."""
    parts: list[str] = []
    current = ""
    for char in chunk:
        if _is_word_char(char):
            current += char
        elif current:
            parts.append(current)
            current = ""
    if current:
        parts.append(current)
    return parts


def _base(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold().translate(IGNORED)


def _squeeze(word: str) -> str:
    return REPEATS.sub(r"\1", word)


def _join_single_letters(words: list[str]) -> list[str]:
    """ "f u c k" → "fuck". Runs of two letters or more only; ordinary words pass through."""
    joined: list[str] = []
    run: list[str] = []
    for word in words:
        if len(word) == 1:
            run.append(word)
            continue
        if run:
            joined.append("".join(run))
            run = []
        joined.append(word)
    if run:
        joined.append("".join(run))
    return joined


def _sequences(text: str) -> list[list[str]]:
    """The readings of a text to match: words split at symbols, and symbols removed ("f.u.c.k")."""
    split: list[str] = []
    glued: list[str] = []
    for chunk in _base(text).split():
        if LATIN.search(chunk):
            chunk = chunk.translate(SUBSTITUTIONS)
        parts = [_squeeze(part) for part in _parts(chunk)]
        split.extend(parts)
        if parts:
            glued.append(_squeeze("".join(parts)))
    return [_join_single_letters(split), _join_single_letters(glued)]


@lru_cache(maxsize=4)
def _parse(listing: str) -> tuple[tuple[str, tuple[str, ...]], ...]:
    entries = []
    for line in listing.splitlines():
        entry = line.strip()
        if entry and not entry.startswith("#"):
            words = tuple(_squeeze(part) for part in _parts(_base(entry)))
            if words:
                entries.append((entry, words))
    return tuple(entries)


def _contains(words: list[str], wanted: tuple[str, ...]) -> bool:
    size = len(wanted)
    return any(tuple(words[i : i + size]) == wanted for i in range(len(words) - size + 1))


def find_listed(text: str, listing: str) -> list[str]:
    """The entries of `listing` (one per line) found in `text`, as written in the list."""
    entries = _parse(listing)
    if not entries:
        return []
    readings = _sequences(text)
    return [
        entry
        for entry, wanted in entries
        if any(_contains(reading, wanted) for reading in readings)
    ]
