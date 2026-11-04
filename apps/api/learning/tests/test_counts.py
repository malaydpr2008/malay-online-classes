"""The Most watched sort's number (FR-024a, research R11)."""

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.utils import timezone

from courses.models import CoursePage, LessonPage
from courses.tests.factories import course, site
from learning.models import LessonProgress
from learning.tasks import refresh_course_counts

pytestmark = pytest.mark.django_db


def start(user, page, how_many=1):
    for lesson in LessonPage.objects.descendant_of(page).order_by("path")[:how_many]:
        LessonProgress.objects.create(user=user, lesson=lesson, last_touched_at=timezone.now())


def learners(page):
    return CoursePage.objects.get(pk=page.pk).learners_started


def users(count):
    model = get_user_model()
    return [
        model.objects.create_user(email=f"u{i}@example.com", password="x") for i in range(count)
    ]


def test_counts_distinct_learners_per_course():
    site()
    busy = course(slug="busy", title="Busy", chapters=1, lessons=2)
    quiet = course(slug="quiet", title="Quiet", chapters=1, lessons=2)
    empty = course(slug="empty", title="Empty", chapters=1, lessons=2)
    one, two = users(2)
    start(one, busy, how_many=2)  # two lessons, one learner
    start(two, busy)
    start(one, quiet)
    assert refresh_course_counts() == 2
    assert (learners(busy), learners(quiet), learners(empty)) == (2, 1, 0)
    assert refresh_course_counts() == 0  # nothing changed, nothing written


def test_a_learner_leaving_lowers_the_count():
    site()
    page = course(slug="busy", title="Busy", chapters=1, lessons=1)
    one, = users(1)  # fmt: skip
    start(one, page)
    refresh_course_counts()
    one.delete()
    refresh_course_counts()
    assert learners(page) == 0


def test_most_watched_orders_the_catalog_and_the_number_stays_private():
    site()
    quiet = course(slug="quiet", title="Quiet", chapters=1, lessons=1)
    busy = course(slug="busy", title="Busy", chapters=1, lessons=1)
    course(slug="never", title="Never", chapters=1, lessons=1)
    one, two = users(2)
    start(one, busy)
    start(two, busy)
    start(one, quiet)
    refresh_course_counts()
    response = Client().get("/api/v1/courses/", {"sort": "most_watched"})
    body = response.json()
    assert [row["slug"] for row in body["results"]][:2] == ["busy", "quiet"]
    assert body["applied"]["sort"] == "most_watched"
    assert "learners_started" not in response.content.decode()
