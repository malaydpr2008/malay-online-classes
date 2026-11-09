import pytest

from search import lexical
from search.tests.factories import library

pytestmark = pytest.mark.django_db


@pytest.fixture
def lib():
    return library()


def keys(text, kind):
    return lexical.ranked(lexical.parse(text), [kind])[kind]


def test_exact_and_prefix_words(lib):
    assert lib["loops"].translation_key in keys("loops", "lesson")
    assert lib["quadratic"].translation_key in keys(
        "quadr", "lesson"
    )  # typing: last word is a prefix


def test_typo_is_corrected_against_the_lexicon(lib):
    parsed = lexical.parse("quadratc equations")
    assert "quadratic" in parsed.corrections["quadratc"]
    assert lib["quadratic"].translation_key in keys("quadratc", "lesson")


def test_known_words_and_short_words_are_not_corrected(lib):
    assert lexical.parse("loops").corrections == {}
    assert lexical.parse("lop").corrections == {}  # under 4 characters


def test_title_beats_body(lib):
    ranked = keys("quadratic", "lesson")
    assert ranked[0] == lib["quadratic"].translation_key


def test_hindi_words_match(lib):
    from courses.tests.factories import translate_course
    from search import indexing

    translate_course(lib["algebra"])
    indexing.index_item("course", lib["algebra"].translation_key)
    assert lib["algebra"].translation_key in keys("बीजगणित", "course")


def test_symbols_and_numbers_do_not_empty_the_query():
    assert lexical.parse("c++").words == ["c"]
    assert lexical.parse("class 10").words == ["class", "10"]
    assert lexical.parse("?!…").empty
    assert lexical.parse("x" * 500).words[0] == "x" * 200  # cut to MAX_QUERY_CHARS


def test_restrict_limits_keys(lib):
    parsed = lexical.parse("equations")
    only = {"lesson": [lib["linear"].translation_key]}
    assert lexical.ranked(parsed, ["lesson"], restrict=only)["lesson"] == [
        lib["linear"].translation_key
    ]


def test_edit_distance_counts_a_swap_as_one():
    assert lexical.edit_distance("pyhton", "python", 2) == 1
    assert lexical.edit_distance("variabel", "variable", 2) == 1
    assert lexical.edit_distance("algbra", "algebra", 2) == 1
    assert lexical.edit_distance("cat", "dogs", 1) == 2  # stops early: over the limit
    assert lexical.max_edits("loop") == 1 and lexical.max_edits("photosynthsis") == 3


def test_swapped_letters_and_hindi_typos_are_corrected(lib):
    assert "python" in lexical.corrections("pyhton")
    from search.models import SearchTerm

    SearchTerm.objects.create(word="त्रिभुज", locale="hi")
    assert "त्रिभुज" in lexical.corrections("त्रिभज")
