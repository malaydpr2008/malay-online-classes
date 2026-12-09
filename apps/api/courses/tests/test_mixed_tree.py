"""A course whose language versions hold different lessons is read as one tree (slice 018d US1,
Clarifications Q1, research R4, R5)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient
from wagtail.models import Locale
from wagtail_localize.models import Translation, TranslationSource

from core.tests import language_fixtures as build
from courses.models import ChapterPage, CoursePage, LessonPage
from courses.public import _merge, public_lessons

pytestmark = pytest.mark.django_db


@dataclass
class Row:
    translation_key: str


def keys(rows: list[Any]) -> list[str]:
    return [row.translation_key for row in rows]


@pytest.mark.parametrize(
    ("english", "hindi", "merged"),
    [
        (["a", "b"], ["x", "a", "b"], ["x", "a", "b"]),  # Hindi-only first
        (["a", "b"], ["a", "x", "b"], ["a", "x", "b"]),  # in the middle
        (["a", "b"], ["a", "b", "x"], ["a", "b", "x"]),  # last
        (["a", "b"], ["a", "x", "y", "b"], ["a", "x", "y", "b"]),  # consecutive extras
        (["a", "b"], ["b", "a"], ["a", "b"]),  # the reader's version decides shared order
        ([], ["x", "y"], ["x", "y"]),  # nothing in English
    ],
)
def test_merge_places_extras_after_their_anchor(english, hindi, merged) -> None:
    rows = _merge([[Row(k) for k in english], [Row(k) for k in hindi]])
    assert keys(rows) == merged


@pytest.fixture
def mixed() -> dict[str, Any]:
    cache.clear()
    build.ensure_site()
    build.courses_index("hi")
    return build.mixed_course()


def lesson_slugs(data: dict[str, Any]) -> list[str]:
    return [ref["slug"] for chapter in data["chapters"] for ref in chapter["lessons"]]


def test_english_reader_sees_hindi_only_lesson_and_chapter_in_place(mixed) -> None:
    data = APIClient().get("/api/v1/courses/mixed-course/", {"locale": "en"}).json()
    assert lesson_slugs(data) == ["lesson-1-1", "beech-ka-path", "lesson-1-2", "lesson-2-1",
                                  "lesson-2-2", "antim-path"]  # fmt: skip
    middle = data["chapters"][0]["lessons"][1]
    assert middle["content_locale"] == "hi" and middle["fallback"] is True
    assert middle["path"] == "/courses/mixed-course/beech-ka-path"
    last = data["chapters"][-1]
    assert last["slug"] == "atirikt-adhyay" and last["content_locale"] == "hi"
    assert data["chapters"][0]["lessons"][0]["content_locale"] == "en"


def test_hindi_reader_sees_every_lesson_in_hindi(mixed) -> None:
    data = APIClient().get("/api/v1/courses/mixed-course/", {"locale": "hi"}).json()
    assert len(lesson_slugs(data)) == 6
    chapter_one = data["chapters"][0]["lessons"]
    assert [ref["content_locale"] for ref in chapter_one] == ["hi", "hi", "hi"]


def test_previous_and_next_step_across_the_hindi_only_lesson(mixed) -> None:
    url = "/api/v1/courses/mixed-course/lessons/{}/"
    data = APIClient().get(url.format("beech-ka-path"), {"locale": "en"}).json()
    assert data["lesson"]["content_locale"] == "hi"
    assert data["prev"]["slug"] == "lesson-1-1" and data["next"]["slug"] == "lesson-1-2"
    assert data["position"] == 2 and data["total"] == 6
    after = APIClient().get(url.format("lesson-1-2"), {"locale": "en"}).json()
    assert after["prev"]["slug"] == "beech-ka-path"


def test_totals_count_the_union_and_match_on_both_versions(mixed) -> None:
    english = CoursePage.objects.get(pk=mixed["en"].pk)
    hindi = CoursePage.objects.get(pk=mixed["hi"].pk)
    assert english.lesson_count == hindi.lesson_count == 6
    assert english.total_minutes == hindi.total_minutes
    assert len(public_lessons(english)) == len(public_lessons(hindi)) == 6
    assert english.total_minutes > 0


def test_wagtail_localize_sync_keeps_the_hindi_only_lesson(mixed) -> None:
    """The translation editor's "Sync translated pages" re-saves the Hindi course and chapter from
    the English ones (plan § Risks): the Hindi-only lesson and its position must survive."""
    hindi_locale = Locale.objects.get(language_code="hi")
    english_chapter = ChapterPage.objects.child_of(mixed["en"]).order_by("path").first()
    for source_page in (mixed["en"], english_chapter):
        source, _ = TranslationSource.get_or_create_from_instance(source_page)
        source.update_from_db()
        translation, _ = Translation.objects.get_or_create(
            source=source, target_locale=hindi_locale
        )
        translation.save_target(publish=True)
    cache.clear()
    middle = LessonPage.objects.get(pk=mixed["middle"].pk)
    assert middle.live
    data = APIClient().get("/api/v1/courses/mixed-course/", {"locale": "en"}).json()
    assert lesson_slugs(data)[:3] == ["lesson-1-1", "beech-ka-path", "lesson-1-2"]
    assert lesson_slugs(data)[-1] == "antim-path"
