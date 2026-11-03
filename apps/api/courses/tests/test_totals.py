"""Denormalised course facts and the public rule (FR-009, FR-010, research R4)."""

import pytest

from courses.models import ChapterPage, CoursePage, LessonPage
from courses.public import public_courses, public_lessons

from .factories import course, site, translate_course

pytestmark = pytest.mark.django_db


def test_totals_are_computed_from_public_lessons():
    site()
    page = course(chapters=3, lessons=2, words_per_lesson=400)
    # 6 articles of 402 words (3 min each) + 1 resource lesson (5 min)
    assert page.lesson_count == 7
    assert page.total_minutes == 6 * 3 + 5
    assert page.content_updated_at is not None


def test_unpublishing_a_lesson_or_chapter_updates_totals():
    site()
    page = course(chapters=2, lessons=2, resource_lesson=False)
    LessonPage.objects.get(slug="lesson-1-1").unpublish()
    page.refresh_from_db()
    assert page.lesson_count == 3
    ChapterPage.objects.get(slug="chapter-2").unpublish()
    page.refresh_from_db()
    assert page.lesson_count == 1  # lessons of an unpublished chapter don't count


def test_republishing_the_course_keeps_totals():
    site()
    page = course(chapters=1, lessons=2, resource_lesson=False)
    page.save_revision().publish()
    page.refresh_from_db()
    assert page.lesson_count == 2


def test_hindi_totals_use_hindi_reading_speed():
    site()
    page = course(chapters=1, lessons=1, resource_lesson=False, words_per_lesson=600)
    hi = translate_course(page)
    assert page.total_minutes == 4  # 602 / 200
    assert hi.lesson_count == 1
    assert hi.total_minutes == 5  # 602 / 150


def test_public_rule():
    site()
    live = course("Live", "live")
    draft = course("Draft", "draft", publish=False)
    empty = course("Empty", "empty", chapters=0, resource_lesson=False)
    public = set(public_courses().values_list("slug", flat=True))
    assert public == {"live"}
    assert draft.lesson_count == 7 and not CoursePage.objects.get(pk=draft.pk).live
    assert empty.lesson_count == 0
    # unpublishing the courses section hides everything
    live.get_parent().unpublish()
    assert not public_courses().exists()


def test_reading_order_crosses_chapters():
    site()
    page = course(chapters=2, lessons=2, resource_lesson=False)
    assert [lesson.slug for lesson in public_lessons(page)] == [
        "lesson-1-1",
        "lesson-1-2",
        "lesson-2-1",
        "lesson-2-2",
    ]
