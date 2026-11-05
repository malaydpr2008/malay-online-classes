"""What can be liked and discussed, and what happens as content changes (research R3)."""

from uuid import uuid4

import pytest
from django.contrib.contenttypes.models import ContentType

from courses.models import CoursePage, LessonPage
from courses.tests.factories import course, ready_video, site, video_lesson
from engagement import targets
from engagement.models import Comment, Like

pytestmark = pytest.mark.django_db


@pytest.fixture
def page():
    site()
    return course(chapters=1, lessons=1, resource_lesson=False)


def test_resolves_course_and_lesson_to_english_pages(page):
    lesson = LessonPage.objects.descendant_of(page).get()
    found_course = targets.resolve("course", page.translation_key)
    assert found_course is not None and found_course.page.pk == page.pk
    found = targets.resolve("lesson", lesson.translation_key)
    assert found is not None and found.page.pk == lesson.pk
    assert found.course.pk == page.pk


def test_unknown_or_unpublished_is_none(page):
    assert targets.resolve("course", uuid4()) is None
    assert targets.resolve("question", page.translation_key) is None
    page.unpublish()
    assert targets.resolve("course", page.translation_key) is None


def test_masterclass_lesson_is_refused_and_its_course_accepted():
    site()
    page = course("Masterclass", "masterclass", chapters=1, lessons=0, resource_lesson=False)
    page.format = "masterclass"
    page.save()
    chapter = page.get_children().first().specific
    video_lesson(chapter, ready_video())
    page.refresh_from_db()
    lesson = LessonPage.objects.descendant_of(page).get()
    assert targets.resolve("lesson", lesson.translation_key) is None
    assert targets.resolve("course", page.translation_key) is not None


def test_deleted_page_takes_likes_and_comments(page, learner):
    content_type = ContentType.objects.get_for_model(CoursePage)
    ref = {"content_type": content_type, "object_id": page.pk}
    Like.objects.create(user=learner, **ref)
    Comment.objects.create(author=learner, text="Hello", **ref)
    page.delete()
    assert not Like.objects.filter(**ref).exists()
    assert not Comment.objects.filter(**ref).exists()


def test_unpublishing_keeps_likes_and_comments(page, learner):
    content_type = ContentType.objects.get_for_model(CoursePage)
    ref = {"content_type": content_type, "object_id": page.pk}
    Like.objects.create(user=learner, **ref)
    Comment.objects.create(author=learner, text="Hello", **ref)
    page.unpublish()
    assert Like.objects.filter(**ref).exists()
    assert Comment.objects.filter(**ref).exists()
