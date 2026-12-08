"""Course progress is derived (FR-012, FR-021, data-model.md)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from courses.models import LessonPage
from courses.tests.factories import course, site
from learning.models import LessonProgress
from learning.progress import course_progress

pytestmark = pytest.mark.django_db


@pytest.fixture
def page():
    site()
    return course(chapters=2, lessons=2, resource_lesson=False)


def lesson(slug):
    return LessonPage.objects.get(slug=slug, locale__language_code="en")


def touch(user, slug, done=False, minutes_ago=0):
    return LessonProgress.objects.create(
        user=user,
        lesson=lesson(slug),
        percent=100 if done else 10,
        completed_at=timezone.now() if done else None,
        last_touched_at=timezone.now() - timedelta(minutes=minutes_ago),
    )


def one(user, page):
    return course_progress(user, [page])[0]


def test_not_started_resumes_at_the_first_lesson(learner, page):
    item = one(learner, page)
    assert item.status == "not_started" and item.percent == 0 and item.total == 4
    assert item.resume.slug == "lesson-1-1"


def test_resume_is_the_last_touched_lesson(learner, page):
    touch(learner, "lesson-1-1", minutes_ago=5)
    touch(learner, "lesson-2-1", minutes_ago=1)
    item = one(learner, page)
    assert item.status == "in_progress" and item.resume.slug == "lesson-2-1"


def test_resume_moves_to_the_next_unfinished_after_a_completed_lesson(learner, page):
    touch(learner, "lesson-1-1", done=True, minutes_ago=5)
    touch(learner, "lesson-1-2", done=True, minutes_ago=4)
    touch(learner, "lesson-2-1", done=True, minutes_ago=1)
    item = one(learner, page)
    assert item.resume.slug == "lesson-2-2" and item.completed == 3 and item.percent == 75


def test_resume_falls_back_to_first_when_nothing_is_left_after(learner, page):
    touch(learner, "lesson-2-2", done=True)
    assert one(learner, page).resume.slug == "lesson-1-1"


def test_completed_only_when_all_public_lessons_are_complete(learner, page):
    for slug in ("lesson-1-1", "lesson-1-2", "lesson-2-1", "lesson-2-2"):
        touch(learner, slug, done=True)
    item = one(learner, page)
    assert item.status == "completed" and item.percent == 100


def test_percent_never_reaches_100_early(learner):
    site()
    page = course(chapters=1, lessons=3, resource_lesson=False, slug="thirds")
    for slug in ("lesson-1-1", "lesson-1-2"):
        LessonProgress.objects.create(
            user=learner,
            lesson=LessonPage.objects.descendant_of(page).get(slug=slug),
            completed_at=timezone.now(),
            last_touched_at=timezone.now(),
        )
    assert one(learner, page).percent == 66


def test_query_count_does_not_grow_with_courses(learner, django_assert_num_queries):
    site()
    pages = [course(chapters=1, lessons=1, slug=f"c{i}", title=f"C{i}") for i in range(4)]
    # versions, chapters, lessons (course_trees), progress rows, lesson anchors (slice 018d)
    with django_assert_num_queries(5):
        course_progress(learner, pages)


def test_endpoint_gives_states_and_localised_resume(api, learner, page):
    touch(learner, "lesson-1-1", done=True)
    body = api.get(f"/api/v1/me/progress/courses/{page.translation_key}/").json()
    assert body["completed"] == 1 and body["total"] == 4 and body["status"] == "in_progress"
    assert body["resume"]["path"] == "/courses/algebra-basics/lesson-1-2"
    assert body["resume"]["key"] == str(lesson("lesson-1-2").translation_key)
    assert body["lessons"][0]["lesson_key"] == str(lesson("lesson-1-1").translation_key)
