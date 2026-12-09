"""Search finds one-language content from both languages (slice 018d US1, FR-001, FR-008).
Standard pages aren't a search kind (slice 010), so courses and lessons stand for US1 here."""

from __future__ import annotations

from typing import Any

import pytest
from rest_framework.test import APIClient

from core.tests import language_fixtures as build
from search import indexing

pytestmark = pytest.mark.django_db


@pytest.fixture
def content() -> dict[str, Any]:
    build.ensure_site()
    build.courses_index("hi")
    hindi = build.hindi_only_course()
    english = build.english_only_course()
    indexing.rebuild()
    indexing.embed_pending()
    return {"hindi": hindi, "english": english}


def results(query: str, locale: str, kind: str) -> list[dict[str, Any]]:
    response = APIClient().get(f"/api/v1/search/{kind}/", {"q": query, "locale": locale})
    assert response.status_code == 200, response.content
    return list(response.json()["results"])


@pytest.mark.parametrize(("locale", "fallback"), [("en", True), ("hi", False)])
def test_hindi_only_course_is_found_once_in_both_languages(content, locale, fallback) -> None:
    rows = [row for row in results("हिंदी कोर्स", locale, "course")
            if row["key"] == str(content["hindi"].translation_key)]  # fmt: skip
    assert len(rows) == 1
    assert rows[0]["content_locale"] == "hi" and rows[0]["fallback"] is fallback
    assert rows[0]["path"] == "/courses/hindi-sample-course"


@pytest.mark.parametrize("locale", ["en", "hi"])
def test_hindi_only_lesson_is_found(content, locale) -> None:
    rows = [row for row in results("पाठ", locale, "lesson")
            if row["path"].startswith("/courses/hindi-sample-course/")]  # fmt: skip
    assert rows and all(row["content_locale"] == "hi" for row in rows)


@pytest.mark.parametrize("locale", ["en", "hi"])
def test_english_only_course_is_found_by_hindi_readers(content, locale) -> None:
    rows = [row for row in results("English only course", locale, "course")
            if row["key"] == str(content["english"].translation_key)]  # fmt: skip
    assert len(rows) == 1 and rows[0]["content_locale"] == "en"
    assert rows[0]["fallback"] is (locale == "hi")


@pytest.mark.parametrize(("locale", "fallback"), [("en", True), ("hi", False)])
def test_hindi_only_question_is_found_once(locale, fallback) -> None:
    build.ensure_site()
    question = build.hindi_only_question()
    indexing.rebuild()
    indexing.embed_pending()
    rows = [row for row in results("भिन्न जोड़ें", locale, "question")
            if row["key"] == str(question.translation_key)]  # fmt: skip
    assert len(rows) == 1
    assert rows[0]["content_locale"] == "hi" and rows[0]["fallback"] is fallback
    assert rows[0]["path"] == "/answers/hindi-sample-question"
