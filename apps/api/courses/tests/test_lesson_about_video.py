"""Lesson API: `about_video` (slice 007a FR-021a), in English, Hindi and the English fallback."""

import pytest
from django.test import Client

from courses.models import LessonPage
from courses.tests.factories import course, site, translate_course

pytestmark = pytest.mark.django_db


def get(lesson, locale="en"):
    return Client().get(f"/api/v1/courses/algebra-basics/lessons/{lesson}/", {"locale": locale})


@pytest.fixture
def page():
    site()
    return course(chapters=1, lessons=2, resource_lesson=False)


def set_about(lesson, text):
    lesson.about_video = text
    lesson.save_revision().publish()


def english(slug):
    return LessonPage.objects.get(slug=slug, locale__language_code="en")


def test_about_video_in_english(page):
    set_about(english("lesson-1-1"), "Watch this first.\n\nhttps://example.com")
    data = get("lesson-1-1").json()
    assert data["lesson"]["about_video"] == "Watch this first.\n\nhttps://example.com"


def test_empty_about_video_is_empty_string(page):
    assert get("lesson-1-2").json()["lesson"]["about_video"] == ""


def test_untranslated_lesson_falls_back_to_english(page):
    set_about(english("lesson-1-1"), "English about")
    data = get("lesson-1-1", "hi").json()
    assert data["lesson"]["fallback"] is True and data["lesson"]["about_video"] == "English about"


def test_hindi_version_has_its_own_text(page):
    set_about(english("lesson-1-1"), "English about")
    translate_course(page)
    hi = LessonPage.objects.get(slug="lesson-1-1", locale__language_code="hi")
    set_about(hi, "हिंदी विवरण")
    assert get("lesson-1-1", "hi").json()["lesson"]["about_video"] == "हिंदी विवरण"
