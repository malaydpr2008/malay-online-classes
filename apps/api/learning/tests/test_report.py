"""Progress reports (US1, FR-001, FR-004, FR-005, research R4, R5)."""

import pytest
from django.core.cache import cache

from courses.models import ChapterPage, LessonPage
from courses.tests.factories import course, ready_video, site, video_lesson
from learning.models import LessonProgress

pytestmark = pytest.mark.django_db


def url(lesson):
    return f"/api/v1/me/progress/lessons/{lesson.translation_key}/"


@pytest.fixture
def page():
    site()
    return course(chapters=1, lessons=2)


@pytest.fixture
def article(page):
    return LessonPage.objects.descendant_of(page).filter(slug="lesson-1-1").get()


@pytest.fixture
def video(page):
    chapter = ChapterPage.objects.child_of(page).first()
    return video_lesson(chapter, ready_video(duration=1000.0))


def test_position_follows_latest_percent_only_rises(api, article):
    assert api.put(url(article), {"position": 60, "percent": 60}, format="json").status_code == 200
    body = api.put(url(article), {"position": 20, "percent": 20}, format="json").json()
    assert body["position"] == 20 and body["percent"] == 60
    assert body["lesson_key"] == str(article.translation_key)
    assert LessonProgress.objects.count() == 1


def test_video_percent_comes_from_duration_not_the_client(api, video):
    body = api.put(url(video), {"position": 500, "percent": 99}, format="json").json()
    assert body["percent"] == 50 and body["completed_at"] is None


def test_position_past_the_end_of_a_shortened_video_is_clamped(api, video):
    body = api.put(url(video), {"position": 5000, "percent": 0}, format="json").json()
    assert body["position"] == 1000 and body["percent"] == 100


def test_youtube_percent_also_comes_from_the_stored_duration(api, page):
    chapter = ChapterPage.objects.child_of(page).first()
    lesson = video_lesson(
        chapter,
        ready_video(duration=200.0, provider="youtube", youtube_id="abc", stream_path=""),
        slug="yt",
    )
    body = api.put(url(lesson), {"position": 30, "percent": 99}, format="json").json()
    assert body["position"] == 30 and body["percent"] == 15


@pytest.mark.parametrize(
    "payload",
    [
        {"position": -1, "percent": 10},
        {"position": 10, "percent": 101},
        {"position": 10, "percent": -1},
        {"percent": 10},
    ],
)
def test_ranges_are_validated(api, article, payload):
    assert api.put(url(article), payload, format="json").status_code == 400
    assert not LessonProgress.objects.exists()


def test_non_public_lesson_is_refused(api, article):
    article.unpublish()
    cache.clear()
    response = api.put(url(article), {"position": 1, "percent": 1}, format="json")
    assert response.status_code == 404
    assert not LessonProgress.objects.exists()


def test_lesson_in_an_unpublished_chapter_is_refused(api, article):
    article.get_parent().specific.unpublish()
    cache.clear()
    assert api.put(url(article), {"position": 1, "percent": 1}, format="json").status_code == 404


def test_unknown_key_is_refused(api):
    response = api.put(
        "/api/v1/me/progress/lessons/00000000-0000-4000-8000-000000000000/",
        {"position": 1, "percent": 1},
        format="json",
    )
    assert response.status_code == 404


def test_the_other_tab_creating_the_row_first_is_not_an_error(learner, article, monkeypatch):
    """Two tabs' first reports: the loser of the insert race uses the winner's row (research R4)."""
    from django.db.models import QuerySet

    from courses.public import public_lesson_facts
    from learning import services

    facts = public_lesson_facts(article.translation_key)
    assert facts is not None
    first_report = services.report(learner, facts, 10, 10)
    original = QuerySet.first
    calls = []

    def blind_once(queryset):
        calls.append(1)
        return None if len(calls) == 1 else original(queryset)

    monkeypatch.setattr(QuerySet, "first", blind_once)  # as if the row didn't exist yet
    second = services.report(
        learner, {"pk": article.pk, "kind": "article", "duration": 0.0}, 20, 20
    )
    assert second.pk == first_report.pk and second.position == 20
    assert LessonProgress.objects.count() == 1
