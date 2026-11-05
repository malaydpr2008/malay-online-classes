"""Completion rules (US2, FR-004, FR-007-FR-009, SC-003)."""

import pytest
from wagtail.models import Page

from courses.models import ChapterPage, LessonPage
from courses.tests.factories import (
    course,
    ready_video,
    site,
    translate_course,
    video_lesson,
)
from learning.models import LessonProgress
from learning.progress import course_progress

pytestmark = pytest.mark.django_db


def url(lesson, suffix=""):
    return f"/api/v1/me/progress/lessons/{lesson.translation_key}/{suffix}"


def put(api, lesson, position, percent):
    return api.put(url(lesson), {"position": position, "percent": percent}, format="json").json()


@pytest.fixture
def page():
    site()
    return course(chapters=1, lessons=2)


@pytest.fixture
def article(page):
    return LessonPage.objects.descendant_of(page).filter(slug="lesson-1-1").get()


@pytest.fixture
def worksheet(page):
    return LessonPage.objects.descendant_of(page).filter(slug="worksheet").get()


@pytest.fixture
def video(page):
    return video_lesson(ChapterPage.objects.child_of(page).first(), ready_video(duration=1000.0))


def test_video_completes_at_90_percent_not_at_89(api, video):
    assert put(api, video, 899, 0)["completed_at"] is None
    assert put(api, video, 900, 0)["completed_at"] is not None


def test_article_completes_at_95_percent_not_at_94(api, article):
    assert put(api, article, 94, 94)["completed_at"] is None
    assert put(api, article, 95, 95)["completed_at"] is not None


def test_resource_never_completes_by_itself(api, worksheet):
    body = put(api, worksheet, 100, 100)
    assert body["completed_at"] is None and body["percent"] == 0


def test_mark_complete_works_on_every_kind_and_is_idempotent(api, worksheet):
    first = api.post(url(worksheet, "complete/")).json()
    second = api.post(url(worksheet, "complete/")).json()
    assert first["completed_at"] is not None
    assert second["completed_at"] == first["completed_at"]


def test_completion_is_sticky_and_keeps_its_date(api, video):
    done = put(api, video, 950, 0)
    again = put(api, video, 10, 0)
    assert again["completed_at"] == done["completed_at"]
    assert again["percent"] == 95 and again["position"] == 10


def test_undo_resets_percent_so_it_does_not_complete_again_at_once(api, video):
    put(api, video, 950, 0)
    undone = api.delete(url(video, "complete/")).json()
    assert undone["completed_at"] is None and undone["percent"] == 0
    assert put(api, video, 100, 0)["completed_at"] is None
    assert put(api, video, 950, 0)["completed_at"] is not None


def test_a_stored_high_percent_does_not_complete_a_lower_report(api, article):
    put(api, article, 90, 90)
    LessonProgress.objects.update(percent=99)
    assert put(api, article, 10, 10)["completed_at"] is None


def test_language_versions_share_one_record(api, learner, page, article):
    hi_course = translate_course(page)
    hi = LessonPage.objects.descendant_of(hi_course).filter(translation_key=article.translation_key)
    assert hi.exists()
    put(api, article, 95, 95)
    assert LessonProgress.objects.filter(user=learner).count() == 1
    item = course_progress(learner, [page])[0]
    assert item.completed == 1
    response = api.get(f"/api/v1/me/progress/courses/{page.translation_key}/", {"locale": "hi"})
    assert response.status_code == 200 and response.json()["completed"] == 1


def test_new_lessons_reopen_a_completed_course(api, learner):
    site()
    page = course(chapters=1, lessons=1, resource_lesson=False, slug="short")
    only = LessonPage.objects.descendant_of(page).get()
    api.post(url(only, "complete/"))
    assert course_progress(learner, [page])[0].status == "completed"
    chapter = ChapterPage.objects.child_of(page).first()
    extra = LessonPage(title="New", slug="new", body=[])
    chapter.add_child(instance=extra)
    extra.save_revision().publish()
    item = course_progress(learner, [Page.objects.get(pk=page.pk).specific])[0]
    assert item.status == "in_progress" and item.completed == 1 and item.total == 2


def test_unpublished_lessons_do_not_count(api, learner, page, article):
    api.post(url(article, "complete/"))
    before = course_progress(learner, [page])[0]
    article.unpublish()
    after = course_progress(learner, [Page.objects.get(pk=page.pk).specific])[0]
    assert after.total == before.total - 1 and after.completed == 0
    assert LessonProgress.objects.filter(user=learner).exists()  # kept in case it returns


def test_auto_complete_threshold_is_in_the_lesson_api(page, video, article, worksheet):
    from django.test import Client

    def threshold(slug):
        response = Client().get(f"/api/v1/courses/algebra-basics/lessons/{slug}/")
        return response.json()["lesson"]["auto_complete_at"]

    assert threshold(video.slug) == 90
    assert threshold(article.slug) == 95
    assert threshold(worksheet.slug) is None
