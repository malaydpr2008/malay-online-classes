"""Slice 018b US4 (research R9): Hindi titles become readable English slugs. This list is the
reference (spec Assumptions); a change of rule shows here first."""

import pytest
from django.utils.text import slugify

from core.slugs import slug_from
from core.transliterate import to_latin

SAMPLES = [
    ("पढ़ने की आदत कैसे बनाएँ", "padhne-ki-aadat-kaise-banaen"),
    ("Python के लिए शुरुआत", "python-ke-liye-shuruaat"),
    ("हिंदी", "hindi"),
    ("भारत", "bharat"),
    ("गणित", "ganit"),
    ("विज्ञान", "vigyan"),
    ("क़लम", "qalam"),
    ("फ़िल्म", "film"),
    # the medial vowel goes as Hindi says it (padhne, rachna): "yojna", the usual spelling in Indian
    # URLs
    ("२०२६ की योजना", "2026-ki-yojna"),
    ("🎨✨", ""),
    # the Owner's subjects: art, game development, maths
    ("कला", "kala"),
    ("रंग", "rang"),
    ("चित्र", "chitra"),
    ("रचना", "rachna"),
    ("कहानी", "kahani"),
    ("खेल", "khel"),
    ("ज्यामिति", "jyamiti"),
    ("उत्तर", "uttar"),
    ("अभ्यास", "abhyas"),
    ("शिक्षा", "shiksha"),
    ("सीखना", "sikhna"),
    ("समझ", "samajh"),
    ("लड़का", "ladka"),
    ("सत्य", "satya"),
    ("एक और नई कहानी है", "ek-aur-nai-kahani-hai"),
]


@pytest.mark.parametrize(("title", "slug"), SAMPLES)
def test_hindi_titles_read_as_people_spell_them(title: str, slug: str) -> None:
    assert slugify(to_latin(title)) == slug
    assert slug_from(title) == slug


def test_latin_passes_through_and_symbols_break_words() -> None:
    assert to_latin("Algebra basics") == "Algebra basics"
    assert slug_from("गणित। Algebra, part 2") == "ganit-algebra-part-2"


def test_a_long_title_is_cut_without_a_trailing_hyphen() -> None:
    slug = slug_from("पढ़ने की आदत कैसे बनाएँ", 12)
    assert slug == "padhne-ki-aa"[:12].strip("-")
    assert not slug.endswith("-")
