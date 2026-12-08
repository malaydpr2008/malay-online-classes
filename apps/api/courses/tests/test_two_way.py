"""Courses, lessons, subjects and learning paths in one language are public in both (slice 018d
US1, FR-001 to FR-006, FR-019, research R1 to R5)."""

from __future__ import annotations

from typing import Any

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.utils.timezone import now
from rest_framework.test import APIClient
from wagtail.models import Page

from cms.site_setup import ensure_translation
from core.tests import language_fixtures as build
from courses.models import CoursePage, LessonPage
from courses.redirects import resolve as resolve_redirect
from engagement import likes, targets
from learning.models import LessonProgress
from sharing import events
from videos.models import Status

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _site() -> Any:
    cache.clear()
    build.ensure_site()
    build.courses_index("hi")
    yield
    cache.clear()


def get(url: str, locale: str, **params: Any) -> Any:
    return APIClient().get(url, {"locale": locale, **params})


def card(data: dict[str, Any], slug: str) -> list[dict[str, Any]]:
    return [row for row in data["results"] if row["slug"] == slug]


@pytest.fixture
def hindi_course() -> CoursePage:
    return build.hindi_only_course()


def lesson(slug: str) -> LessonPage:
    return LessonPage.objects.get(slug=slug)


# --- Lists ------------------------------------------------------------------------------------


@pytest.mark.parametrize(("locale", "fallback"), [("en", True), ("hi", False)])
def test_catalog_lists_hindi_only_course_once(hindi_course: CoursePage, locale: str, fallback):
    rows = card(get("/api/v1/courses/", locale).json(), "hindi-sample-course")
    assert len(rows) == 1
    assert rows[0]["content_locale"] == "hi" and rows[0]["fallback"] is fallback
    assert rows[0]["path"] == "/courses/hindi-sample-course"


def test_catalog_rows_include_hindi_only_course(hindi_course: CoursePage) -> None:
    data = get("/api/v1/courses/rows/", "en").json()
    slugs = [c["slug"] for row in data["subjects"] for c in row["courses"]]
    assert slugs.count("hindi-sample-course") == 1


@pytest.mark.parametrize("locale", ["en", "hi"])
def test_english_only_course_listed_for_hindi_readers(locale: str) -> None:
    build.english_only_course()
    rows = card(get("/api/v1/courses/", locale).json(), "english-only-course")
    assert len(rows) == 1 and rows[0]["content_locale"] == "en"
    assert rows[0]["fallback"] is (locale == "hi")


def test_draft_hindi_section_hides_hindi_only_course_not_english(hindi_course: CoursePage):
    build.english_only_course()
    build.courses_index("hi").unpublish()
    data = get("/api/v1/courses/", "hi").json()
    assert card(data, "hindi-sample-course") == []
    english = card(data, "english-only-course")
    assert len(english) == 1 and english[0]["fallback"] is True
    assert get("/api/v1/courses/hindi-sample-course/", "en").status_code == 404


# --- Details ----------------------------------------------------------------------------------


@pytest.mark.parametrize(("locale", "fallback"), [("en", True), ("hi", False)])
def test_course_and_lessons_answer_in_both_languages(hindi_course, locale, fallback) -> None:
    data = get("/api/v1/courses/hindi-sample-course/", locale).json()
    assert data["content_locale"] == "hi" and data["fallback"] is fallback
    assert data["path"] == "/courses/hindi-sample-course"
    assert data["translations"] == [{"locale": "hi", "path": "/courses/hindi-sample-course"}]
    slugs = [ref["slug"] for chapter in data["chapters"] for ref in chapter["lessons"]]
    assert slugs == ["pehla-path", "doosra-path"]
    for slug in slugs:
        response = get(f"/api/v1/courses/hindi-sample-course/lessons/{slug}/", locale)
        assert response.status_code == 200
        assert response.json()["lesson"]["content_locale"] == "hi"


@pytest.mark.parametrize("locale", ["en", "hi"])
def test_hindi_only_masterclass(locale: str) -> None:
    build.hindi_only_course("hindi-masterclass", format="masterclass")
    response = get("/api/v1/masterclasses/hindi-masterclass/", locale)
    assert response.status_code == 200
    assert response.json()["course"]["content_locale"] == "hi"


def test_course_with_unpublished_english_version_is_served_in_hindi() -> None:
    build.english_unpublished_course()
    data = get("/api/v1/courses/geometry-basics/", "en").json()
    assert data["content_locale"] == "hi" and data["fallback"] is True
    assert data["path"] == "/courses/geometry-basics"
    assert (
        card(get("/api/v1/courses/", "en").json(), "geometry-basics")[0]["content_locale"] == "hi"
    )


@pytest.mark.parametrize("problem", ["unplayable", "left_playlist"])
def test_hidden_video_lesson_is_hidden_both_ways(hindi_course: CoursePage, problem: str) -> None:
    video_lesson = lesson("doosra-path")
    video = video_lesson.video
    assert video_lesson.kind == "video" and video is not None
    if problem == "unplayable":
        video.stream_path = ""  # never processed: nothing to play
        video.status = Status.FAILED
        video.save()
    else:
        from ytsync.models import ItemState, PlaylistLink, SyncedItem

        link = PlaylistLink.objects.create(playlist_id="PLtest0001", course=hindi_course)
        SyncedItem.objects.create(
            link=link, youtube_id="abcdefghijk", video=video, lesson=video_lesson,
            lesson_key=video_lesson.translation_key, state=ItemState.LEFT,
        )  # fmt: skip
    for locale in ("en", "hi"):
        cache.clear()
        data = get("/api/v1/courses/hindi-sample-course/", locale).json()
        slugs = [ref["slug"] for chapter in data["chapters"] for ref in chapter["lessons"]]
        assert slugs == ["pehla-path"]
        url = "/api/v1/courses/hindi-sample-course/lessons/doosra-path/"
        assert get(url, locale).status_code == 404


# --- Writes on Hindi-only content ---------------------------------------------------------------


@pytest.fixture
def learner() -> Any:
    return get_user_model().objects.create_user(email="l@example.com", password="x-Pass-12345")


def test_progress_like_and_bookmark_on_hindi_only_lesson(hindi_course, learner) -> None:
    client = APIClient()
    client.force_authenticate(learner)
    key = lesson("pehla-path").translation_key
    put = client.put(f"/api/v1/me/progress/lessons/{key}/", {"position": 30, "percent": 30},
                     format="json")  # fmt: skip
    assert put.status_code == 200
    assert client.put(f"/api/v1/me/likes/lesson/{key}/").status_code in (200, 201)
    assert client.put(f"/api/v1/me/bookmarks/lesson/{key}/").status_code in (200, 201)
    assert LessonProgress.objects.filter(user=learner).count() == 1


@pytest.mark.parametrize("language", ["en", "hi"])
def test_share_of_hindi_only_course_and_lesson_is_recorded(hindi_course, language) -> None:
    shared = events.record("course", hindi_course.translation_key, "whatsapp", language)
    assert shared is not None
    assert events.content_path("course", hindi_course.translation_key) == (
        "/courses/hindi-sample-course"
    )
    key = lesson("pehla-path").translation_key
    assert events.record("lesson", key, "copy", language) is not None
    assert events.content_path("lesson", key) == "/courses/hindi-sample-course/pehla-path"


# --- An English version arrives later ----------------------------------------------------------


def _translate_to_english(course: CoursePage, slug: str) -> CoursePage:
    english = ensure_translation(course, "en", title="Hindi first course", slug=slug)
    for chapter in Page.objects.child_of(course).specific():
        ensure_translation(chapter, "en", title="Chapter 1")
        for child in Page.objects.child_of(chapter).specific():
            ensure_translation(child, "en", title=f"Lesson {child.slug}")
    english.refresh_from_db()
    return english


def test_english_version_with_same_slug_keeps_address_likes_and_progress(hindi_course, learner):
    first = lesson("pehla-path")
    target = targets.resolve("lesson", first.translation_key)
    assert target is not None
    likes.like(learner, target)
    LessonProgress.objects.create(user=learner, lesson=first, percent=40, last_touched_at=now())
    _translate_to_english(hindi_course, "hindi-sample-course")
    cache.clear()
    data = get("/api/v1/courses/hindi-sample-course/", "en").json()
    assert data["content_locale"] == "en" and data["fallback"] is False
    assert data["path"] == "/courses/hindi-sample-course"
    target = targets.resolve("lesson", first.translation_key)
    assert target is not None and likes.count_for(target) == 1
    assert LessonProgress.objects.get(user=learner).percent == 40


def test_english_version_with_another_slug_redirects_the_old_address(hindi_course) -> None:
    _translate_to_english(hindi_course, "hindi-first-course")
    cache.clear()
    assert get("/api/v1/courses/hindi-first-course/", "en").status_code == 200
    assert resolve_redirect("/courses/hindi-sample-course") == "/courses/hindi-first-course"


# --- Subjects and learning paths (T025) --------------------------------------------------------


def test_hindi_only_subject_listed_and_served_both_ways() -> None:
    kala = build.hindi_only_subject()
    build.hindi_only_course(subject=kala)
    for locale, fallback in (("en", True), ("hi", False)):
        rows = [s for s in get("/api/v1/subjects/", locale).json() if s["slug"] == "kala"]
        assert len(rows) == 1
        detail = get("/api/v1/subjects/kala/", locale)
        assert detail.status_code == 200
        assert detail.json()["content_locale"] == "hi"
        assert detail.json()["fallback"] is fallback
        filtered = get("/api/v1/courses/", locale, subject="kala").json()
        assert [c["slug"] for c in filtered["results"]] == ["hindi-sample-course"]


def test_hindi_only_learning_path_listed_and_served_both_ways(hindi_course) -> None:
    build.hindi_only_learning_path([hindi_course])
    for locale in ("en", "hi"):
        listed = get("/api/v1/learning-paths/", locale).json()
        rows = listed if isinstance(listed, list) else listed.get("results", [])
        assert [p["slug"] for p in rows].count("hindi-path") == 1
        detail = get("/api/v1/learning-paths/hindi-path/", locale)
        assert detail.status_code == 200
        courses = [item["course"]["slug"] for item in detail.json()["items"]]
        assert courses == ["hindi-sample-course"]
