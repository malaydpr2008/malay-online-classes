"""Translations keep the course structure (US1-6, research R3)."""

import pytest
from wagtail_localize.fields import SynchronizedField, TranslatableField, get_translatable_fields

from courses.models import ChapterPage, CoursePage, LearningPath, LessonPage, PathItem

from .factories import course, site, translate_course

pytestmark = pytest.mark.django_db


def kinds(model):
    return {field.field_name: type(field).__name__ for field in get_translatable_fields(model)}


def test_course_fields_are_translated_or_synchronised():
    fields = kinds(CoursePage)
    for name in ("title", "subtitle", "short_description", "about", "outcomes", "faq", "cover_alt"):
        assert fields[name] == TranslatableField.__name__, name
    for name in (
        "subject",
        "cover",
        "format",
        "level",
        "content_language",
        "course_tags",
        "course_instructors",
        "course_resources",
        "related_courses",
    ):
        assert fields[name] == SynchronizedField.__name__, name
    assert kinds(LessonPage)["kind"] == SynchronizedField.__name__
    assert kinds(LessonPage)["lesson_resources"] == SynchronizedField.__name__
    assert kinds(LearningPath)["items"] == TranslatableField.__name__
    assert kinds(PathItem)["note"] == TranslatableField.__name__
    assert kinds(PathItem)["course"] == SynchronizedField.__name__


def test_translated_course_keeps_structure():
    site()
    page = course(chapters=2, lessons=1, resource_lesson=False)
    hi = translate_course(page)
    assert hi.subject_id == page.subject_id
    assert hi.format == page.format and hi.slug == page.slug
    assert list(hi.course_tags.values_list("tag_id", flat=True)) == list(
        page.course_tags.values_list("tag_id", flat=True)
    )
    assert list(hi.course_instructors.values_list("instructor_id", flat=True)) == list(
        page.course_instructors.values_list("instructor_id", flat=True)
    )
    hi_chapters = ChapterPage.objects.child_of(hi).order_by("path")
    assert [c.slug for c in hi_chapters] == ["chapter-1", "chapter-2"]
