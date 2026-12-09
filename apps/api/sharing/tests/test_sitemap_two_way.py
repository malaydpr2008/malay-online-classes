"""Sitemaps list one-language content with the languages it exists in; preview cards are drawn from
the version that exists (slice 018d US1, FR-010)."""

from __future__ import annotations

from typing import Any

import pytest
from django.test import Client

from cms.site_setup import ensure_translation
from core.tests import language_fixtures as build
from sharing import cards

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _site() -> None:
    build.ensure_site()
    build.courses_index("hi")


def section(name: str) -> dict[str, Any]:
    response = Client().get(f"/api/v1/seo/sitemap/{name}/")
    assert response.status_code == 200, response.content
    return {entry["path"]: entry for entry in response.json()["entries"]}


def test_courses_and_lessons_list_their_own_languages() -> None:
    build.hindi_only_course()
    build.english_only_course()
    courses = section("courses")
    assert courses["/courses/hindi-sample-course"]["locales"] == ["hi"]
    assert courses["/courses/english-only-course"]["locales"] == ["en"]
    lessons = section("lessons")
    assert lessons["/courses/hindi-sample-course/pehla-path"]["locales"] == ["hi"]
    assert lessons["/courses/english-only-course/lesson-1-1"]["locales"] == ["en"]


def test_pages_list_their_own_languages() -> None:
    build.hindi_only_page()
    build.english_only_page()
    both = build.standard_page("en", "both-sample", "Both")
    ensure_translation(both, "hi", title="दोनों")
    pages = section("pages")
    assert pages["/hindi-sample"]["locales"] == ["hi"]
    assert pages["/english-sample"]["locales"] == ["en"]
    assert pages["/both-sample"]["locales"] == ["en", "hi"]


def test_mixed_course_lesson_lists_hindi_only() -> None:
    build.mixed_course()
    lessons = section("lessons")
    assert lessons["/courses/mixed-course/beech-ka-path"]["locales"] == ["hi"]
    assert lessons["/courses/mixed-course/lesson-1-1"]["locales"] == ["en", "hi"]


@pytest.mark.parametrize("locale", ["en", "hi"])
def test_card_of_hindi_only_course_is_drawn_from_the_hindi_version(locale: str) -> None:
    course = build.hindi_only_course()
    card = cards.resolve_card("course", str(course.translation_key), locale)
    assert card is not None and card.title == "केवल हिंदी कोर्स"


def test_questions_list_their_own_languages() -> None:
    build.hindi_only_question()
    build.english_only_question()
    questions = section("questions")
    assert questions["/answers/hindi-sample-question"]["locales"] == ["hi"]
    assert questions["/answers/english-only-question"]["locales"] == ["en"]
