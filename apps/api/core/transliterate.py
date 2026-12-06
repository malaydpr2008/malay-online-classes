"""Devanagari → Latin in everyday Hindi-in-English spelling, for slugs (slice 018b, research R9).

"पढ़ने की आदत" → "padhne ki aadat". Not a scholarly scheme (no diacritics, ī and i are both "i"):
the aim is a slug a Hindi reader recognises. Latin text passes through; other scripts and symbols
are dropped later by `slugify`. The sample list in `core/tests/test_transliterate.py` is the
reference.

Each consonant carries the inherent vowel "a" (schwa) unless a vowel sign or a virama follows.
Schwas are then dropped right to left, the way Hindi speaks: at the end of a word (but kept after a
cluster ending in r, y or v: chitra, satya, tatva), and inside a word between a vowel and a
consonant that has a vowel (padhne, rachna).
"""

import unicodedata
from dataclasses import dataclass

CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "n",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "ळ": "l", "व": "v",
    "श": "sh", "ष": "sh", "स": "s", "ह": "h",
}  # fmt: skip
NUKTA_FORMS = {"क": "q", "ख": "kh", "ग": "g", "ज": "z", "ड": "d", "ढ": "dh", "फ": "f", "य": "y"}
VOWELS = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "i", "उ": "u", "ऊ": "u", "ऋ": "ri",
    "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o", "ऍ": "e",
}  # fmt: skip
SIGNS = {
    "ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u", "ृ": "ri",
    "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ॉ": "o", "ॅ": "e",
}  # fmt: skip
NUKTA, VIRAMA = "\u093c", "\u094d"
NASALS = {"ं": "n", "ँ": "n"}
VISARGA = "\u0903"  # the visarga, said "h"
DIGITS = {chr(0x0966 + n): str(n) for n in range(10)}
GYA = "ज" + VIRAMA + "ञ"  # ज्ञ is said "gy": vigyan
KEEPS_FINAL_SCHWA = {"r", "y", "v"}  # chitra, satya, tatva (but film, dharm)


@dataclass
class Syllable:
    consonant: str  # "" for an independent vowel
    vowel: str  # "" after a virama (part of a cluster)
    schwa: bool  # the vowel is the inherent "a", which may be dropped
    coda: str = ""  # nasal or visarga
    in_cluster: bool = False  # the consonant follows a virama

    def text(self) -> str:
        return self.consonant + self.vowel + self.coda


def _drop_schwas(word: list[Syllable]) -> None:
    last = len(word) - 1
    for i in range(last, -1, -1):
        syllable = word[i]
        if not syllable.schwa or syllable.coda:
            continue
        if i == last:
            kept = syllable.in_cluster and syllable.consonant in KEEPS_FINAL_SCHWA
            if last > 0 and not kept:
                syllable.vowel, syllable.schwa = "", False
            continue
        after = word[i + 1]
        if (
            i > 0
            and word[i - 1].vowel
            and not syllable.in_cluster
            and after.consonant
            and after.vowel
        ):
            syllable.vowel, syllable.schwa = "", False


def to_latin(text: str) -> str:
    text = unicodedata.normalize("NFD", text)  # क़ (U+0958) → क + nukta
    out: list[str] = []
    word: list[Syllable] = []

    def flush() -> None:
        _drop_schwas(word)
        out.append("".join(syllable.text() for syllable in word))
        word.clear()

    i = 0
    while i < len(text):
        char = text[i]
        if text.startswith(GYA, i) or char in CONSONANTS:
            if text.startswith(GYA, i):
                latin, i = "gy", i + len(GYA)
            elif text[i + 1 : i + 2] == NUKTA and char in NUKTA_FORMS:
                latin, i = NUKTA_FORMS[char], i + 2
            else:
                latin, i = CONSONANTS[char], i + 1
            cluster = bool(word) and word[-1].consonant != "" and word[-1].vowel == ""
            word.append(Syllable(latin, "a", True, in_cluster=cluster))
            continue
        if char == VIRAMA and word:
            word[-1].vowel, word[-1].schwa = "", False
        elif char in SIGNS and word:
            word[-1].vowel, word[-1].schwa = SIGNS[char], False
        elif char in NASALS or char == VISARGA:
            sound = NASALS.get(char, "h")
            if word:
                word[-1].coda += sound
            else:
                out.append(sound)
        elif char in VOWELS:
            latin = VOWELS[char]
            if latin in ("e", "ai") and word and word[-1].vowel == "i":
                latin = "y" + latin  # लिए → liye
            word.append(Syllable("", latin, False))
        elif char in DIGITS:
            flush()
            out.append(DIGITS[char])
        elif char == NUKTA:
            pass  # a nukta on a letter without a Latin form of its own
        else:
            flush()
            out.append(" " if "ऀ" <= char <= "ॿ" else char)  # danda, other signs: a break
        i += 1
    flush()
    return "".join(out)
