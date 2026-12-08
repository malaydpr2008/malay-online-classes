"""Lesson reader API (US2-3/5/6, FR-022, research R8)."""

import pytest
from django.test import Client

from courses.models import LessonPage, LessonResource

from .factories import course, make_document, rich_text, site, translate_course

pytestmark = pytest.mark.django_db


def get(lesson, locale="en", slug="algebra-basics"):
    return Client().get(f"/api/v1/courses/{slug}/lessons/{lesson}/", {"locale": locale})


def test_prev_next_cross_chapters():
    site()
    course(chapters=2, lessons=2, resource_lesson=False)
    first = get("lesson-1-1").json()
    assert first["prev"] is None and first["next"]["slug"] == "lesson-1-2"
    assert first["position"] == 1 and first["total"] == 4
    boundary = get("lesson-1-2").json()
    assert boundary["next"]["slug"] == "lesson-2-1"
    chapter = {"slug": "chapter-1", "title": "Chapter 1", "content_locale": "en"}
    assert boundary["chapter"] == chapter
    last = get("lesson-2-2").json()
    assert last["next"] is None and last["prev"]["slug"] == "lesson-2-1"
    assert last["course"]["path"] == "/courses/algebra-basics"


def test_draft_lesson_is_skipped_and_404():
    site()
    course(chapters=1, lessons=3, resource_lesson=False)
    LessonPage.objects.get(slug="lesson-1-2").unpublish()
    assert get("lesson-1-1").json()["next"]["slug"] == "lesson-1-3"
    assert get("lesson-1-2").status_code == 404
    assert get("nope").status_code == 404
    assert get("lesson-1-1", slug="nope").status_code == 404


def test_toc_ids_match_body_headings():
    site()
    page = course(chapters=1, lessons=1, resource_lesson=False)
    lesson = LessonPage.objects.descendant_of(page).get()
    lesson.body = [
        rich_text(
            "<h2>Linear equations</h2><p>x</p><h3>Worked example</h3><h2>Linear equations</h2>"
        )
    ]
    lesson.save_revision().publish()
    data = get("lesson-1-1").json()["lesson"]
    assert data["toc"] == [
        {"id": "linear-equations", "text": "Linear equations", "level": 2},
        {"id": "worked-example", "text": "Worked example", "level": 3},
        {"id": "linear-equations-2", "text": "Linear equations", "level": 2},
    ]
    html = data["body"][0]["value"]["body"]
    assert '<h2 id="linear-equations">' in html and '<h2 id="linear-equations-2">' in html


def test_lesson_resources_and_curriculum():
    site()
    page = course(chapters=1, lessons=1)
    worksheet = LessonPage.objects.descendant_of(page).get(slug="worksheet")
    LessonResource.objects.create(page=worksheet, document=make_document())
    data = get("worksheet").json()
    assert data["lesson"]["kind"] == "resource"
    assert data["lesson"]["resources"][0]["title"] == "Worksheet"
    assert [item["slug"] for item in data["curriculum"][0]["lessons"]] == [
        "lesson-1-1",
        "worksheet",
    ]


def test_hindi_lesson_and_fallback():
    site()
    page = course(chapters=1, lessons=1, resource_lesson=False)
    data = get("lesson-1-1", "hi").json()
    assert data["lesson"]["fallback"] is True and data["lesson"]["content_locale"] == "en"
    translate_course(page)
    data = get("lesson-1-1", "hi").json()
    assert data["lesson"]["fallback"] is False
    assert data["lesson"]["title"] == "पाठ 1.1"
    assert data["course"]["title"] == "बीजगणित की बुनियाद"
    assert data["chapter"]["title"] == "अध्याय 1"
