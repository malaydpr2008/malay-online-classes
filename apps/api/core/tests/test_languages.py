"""The two-way language rule (slice 018d, research R1): lead version and shown version."""

from __future__ import annotations

import pytest

from core.languages import lead, serve, shown_language
from courses.models import CoursePage

from . import language_fixtures as build

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _site():
    build.ensure_site()


def live_courses():
    return CoursePage.objects.live()


def test_lead_keeps_english_when_both_exist():
    en = build.course("Algebra", "algebra", chapters=1, lessons=1, resource_lesson=False)
    build.translate_course(en)
    rows = list(lead(live_courses()))
    assert [row.pk for row in rows] == [en.pk]
    assert rows[0].shown_language == "en"


def test_lead_keeps_the_hindi_row_of_a_hindi_only_item():
    hi = build.hindi_only_course()
    rows = list(lead(live_courses()))
    assert [row.pk for row in rows] == [hi.pk]
    assert rows[0].shown_language == "hi"


def test_one_row_per_item_with_both_kinds_present():
    en = build.english_only_course()
    hi = build.hindi_only_course()
    both = build.course("Algebra", "algebra", chapters=1, lessons=1, resource_lesson=False)
    build.translate_course(both)
    assert {row.pk for row in lead(live_courses())} == {en.pk, hi.pk, both.pk}


def test_english_unpublished_makes_the_hindi_the_lead():
    pair = build.english_unpublished_course()
    rows = list(lead(live_courses()))
    assert [row.pk for row in rows] == [pair["hi"].pk]


def test_serve_both_ways():
    hi_only = build.hindi_only_course()
    both = build.course("Algebra", "algebra", chapters=1, lessons=1, resource_lesson=False)
    both_hi = build.translate_course(both)
    rows = list(lead(live_courses()))

    english = serve(rows, "en")
    assert english[hi_only.translation_key] == (hi_only, True)  # Hindi shown to an English reader
    assert english[both.translation_key] == (both, False)

    hindi = serve(rows, "hi")
    assert hindi[hi_only.translation_key] == (hi_only, False)
    assert hindi[both.translation_key][0].pk == both_hi.pk
    assert hindi[both.translation_key][1] is False


def test_serve_falls_back_when_the_reader_version_is_a_draft():
    both = build.course("Algebra", "algebra", chapters=1, lessons=1, resource_lesson=False)
    both_hi = build.translate_course(both)
    both_hi.unpublish()
    assert serve([both], "hi")[both.translation_key] == (both, True)


def test_english_reader_of_a_hindi_lead_gets_hindi_with_fallback():
    pair = build.english_unpublished_course()
    served = serve(list(lead(live_courses())), "en")
    page, fallback = served[pair["hi"].translation_key]
    assert page.pk == pair["hi"].pk
    assert fallback is True
    assert shown_language(page) == "hi"


def test_serve_queries_do_not_grow_with_rows(django_assert_max_num_queries):
    for n in range(4):
        build.hindi_only_course(slug=f"hindi-{n}")
    rows = list(lead(live_courses()))
    assert len(rows) == 4
    with django_assert_max_num_queries(2):
        serve(rows, "en")
        serve(rows, "hi")


def test_snippets_follow_the_same_rule():
    from courses.models import Subject

    english = build.english_subject()
    hindi = build.hindi_only_subject()
    rows = list(lead(Subject.objects.all()))
    assert {row.pk for row in rows} == {english.pk, hindi.pk}
    served = serve(rows, "en")
    assert served[hindi.translation_key] == (hindi, True)
