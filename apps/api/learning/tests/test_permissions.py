"""Own data only (FR-005, FR-027)."""

import pytest
from rest_framework.test import APIClient

from courses.models import LessonPage
from courses.tests.factories import course, site
from learning.models import LessonProgress
from learning.views import ProgressWriteThrottle

pytestmark = pytest.mark.django_db


@pytest.fixture
def page():
    site()
    return course(chapters=1, lessons=1)


def test_anonymous_gets_401(page):
    lesson = LessonPage.objects.descendant_of(page).first()
    client = APIClient()
    payload = {"position": 1, "percent": 1}
    report = client.put(
        f"/api/v1/me/progress/lessons/{lesson.translation_key}/", payload, format="json"
    )
    assert report.status_code in (401, 403)
    assert client.get(f"/api/v1/me/progress/courses/{page.translation_key}/").status_code in (
        401,
        403,
    )
    assert not LessonProgress.objects.exists()


def test_other_users_progress_is_not_visible(api, other, page):
    lesson = LessonPage.objects.descendant_of(page).filter(slug="lesson-1-1").get()
    client = APIClient()
    client.force_authenticate(other)
    client.put(
        f"/api/v1/me/progress/lessons/{lesson.translation_key}/",
        {"position": 90, "percent": 96},
        format="json",
    )
    body = api.get(f"/api/v1/me/progress/courses/{page.translation_key}/").json()
    assert body["lessons"] == [] and body["completed"] == 0 and body["status"] == "not_started"


def test_write_throttle_scope():
    assert ProgressWriteThrottle.scope == "progress_write"
