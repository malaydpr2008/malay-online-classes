"""A Visitor's device progress joins the account (US3, FR-017, SC-002)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from courses.models import ChapterPage, LessonPage
from courses.tests.factories import course, ready_video, site, video_lesson
from learning.models import LessonProgress
from learning.views import ProgressMergeThrottle

pytestmark = pytest.mark.django_db

URL = "/api/v1/me/progress/merge/"
NOW = timezone.now()


def iso(minutes_ago=0):
    return (NOW - timedelta(minutes=minutes_ago)).isoformat()


def entry(lesson, position=10, percent=10, completed_at=None, touched_at=None):
    return {
        "lesson_key": str(lesson.translation_key),
        "position": position,
        "percent": percent,
        "completed_at": completed_at,
        "touched_at": touched_at or iso(),
    }


@pytest.fixture
def page():
    site()
    return course(chapters=1, lessons=2)


@pytest.fixture
def article(page):
    return LessonPage.objects.descendant_of(page).filter(slug="lesson-1-1").get()


@pytest.fixture
def second(page):
    return LessonPage.objects.descendant_of(page).filter(slug="lesson-1-2").get()


def merge(api, *entries):
    return api.post(URL, {"entries": list(entries)}, format="json")


def row(user, lesson):
    return LessonProgress.objects.get(user=user, lesson=lesson)


def test_new_entries_become_records(api, learner, article, second):
    response = merge(api, entry(article, 40, 40), entry(second, completed_at=iso(5)))
    assert response.status_code == 200 and response.json() == {"merged": 2, "skipped": 0}
    assert row(learner, article).percent == 40
    assert row(learner, second).completed_at is not None


def existing(learner, lesson, **fields):
    values = {"position": 100, "percent": 70, "last_touched_at": NOW - timedelta(minutes=10)}
    return LessonProgress.objects.create(user=learner, lesson=lesson, **{**values, **fields})


def test_highest_percent_and_newest_position_win(api, learner, article):
    existing(learner, article)
    merge(api, entry(article, position=20, percent=30, touched_at=iso(1)))
    saved = row(learner, article)
    assert saved.percent == 70 and saved.position == 20


def test_an_older_device_position_does_not_overwrite(api, learner, article):
    existing(learner, article, position=80)
    merge(api, entry(article, position=20, percent=90, touched_at=iso(60)))
    saved = row(learner, article)
    assert saved.position == 80 and saved.percent == 90


def test_completion_wins_and_keeps_the_earliest_date(api, learner, article):
    first = NOW - timedelta(days=2)
    existing(learner, article, completed_at=first)
    merge(api, entry(article, completed_at=iso(5)))
    assert row(learner, article).completed_at == first
    merge(api, entry(article, completed_at=(first - timedelta(days=1)).isoformat()))
    assert row(learner, article).completed_at == first - timedelta(days=1)


def test_device_completion_beats_a_not_complete_record(api, learner, article):
    existing(learner, article)
    merge(api, entry(article, completed_at=iso(5)))
    assert row(learner, article).completed_at is not None


def test_server_rules_apply_to_the_reported_numbers(api, learner, page, article):
    merge(api, entry(article, position=96, percent=96))
    assert row(learner, article).completed_at is not None
    video = video_lesson(ChapterPage.objects.child_of(page).first(), ready_video(duration=1000.0))
    merge(api, entry(video, position=100, percent=99))  # a claim the stored duration contradicts
    saved = row(learner, video)
    assert saved.percent == 10 and saved.completed_at is None


def test_merging_twice_changes_nothing(api, learner, article):
    item = entry(article, 40, 40, completed_at=iso(5), touched_at=iso(2))
    merge(api, item)
    fields = ("position", "percent", "completed_at", "last_touched_at")
    first = LessonProgress.objects.filter(user=learner).values(*fields).get()
    assert merge(api, item).json() == {"merged": 1, "skipped": 0}
    assert LessonProgress.objects.filter(user=learner).values(*fields).get() == first


def test_bad_entries_are_skipped_without_failing_the_rest(api, learner, page, article, second):
    second.unpublish()
    response = merge(
        api,
        entry(article),
        entry(second),  # not public
        {"lesson_key": "not-a-uuid", "position": 1, "percent": 1},
        {**entry(article), "percent": 500},
        {**entry(article), "position": -3},
        {**entry(article), "touched_at": "yesterday"},
        "nonsense",
        {"lesson_key": "00000000-0000-4000-8000-000000000000", "position": 1, "percent": 1,
         "completed_at": None, "touched_at": iso()},
    )  # fmt: skip
    assert response.status_code == 200
    assert response.json() == {"merged": 1, "skipped": 7}
    assert LessonProgress.objects.filter(user=learner).count() == 1


@pytest.mark.parametrize("body", [{}, {"entries": "x"}, ["x"], {"entries": None}])
def test_an_unusable_body_is_a_400(api, body):
    assert api.post(URL, body, format="json").status_code == 400


def test_at_most_500_entries_are_read(api, learner, article):
    items = [entry(article)] * 501
    assert merge(api, *items).json() == {"merged": 500, "skipped": 1}


def test_future_dates_are_clamped(api, learner, article):
    future = (NOW + timedelta(days=30)).isoformat()
    merge(api, entry(article, completed_at=future, touched_at=future))
    saved = row(learner, article)
    assert saved.last_touched_at <= timezone.now()
    assert saved.completed_at <= timezone.now()


def test_throttle_scope():
    assert ProgressMergeThrottle.scope == "progress_merge"


def test_anonymous_is_refused(article):
    from rest_framework.test import APIClient

    assert APIClient().post(URL, {"entries": []}, format="json").status_code in (401, 403)
