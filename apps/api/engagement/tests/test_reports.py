"""Reporting: once per person, never your own, and a report alone hides nothing (FR-015)."""

import pytest

from courses.tests.factories import course, site
from engagement.models import Comment, Report
from engagement.views import CommentReportThrottle

pytestmark = pytest.mark.django_db


@pytest.fixture
def page():
    site()
    return course(chapters=1, lessons=1, resource_lesson=False)


@pytest.fixture
def comment(api, page):
    url = f"/api/v1/engagement/course/{page.translation_key}/comments/"
    return api.post(url, {"text": "Something"}, format="json").json()["id"]


def report(client, pk, **body):
    return client.post(f"/api/v1/comments/{pk}/report/", {"reason": "abuse", **body}, format="json")


def test_report_is_recorded_and_the_comment_stays_public(api_other, anon, page, comment):
    assert report(api_other, comment, note="Rude").status_code == 201
    row = Report.objects.get()
    assert (row.reason, row.note, row.closed_at) == ("abuse", "Rude", None)
    url = f"/api/v1/engagement/course/{page.translation_key}/comments/"
    assert anon.get(url).json()["results"][0]["status"] == "visible"


def test_second_report_records_nothing_and_shows_as_reported(api_other, page, comment):
    report(api_other, comment)
    assert report(api_other, comment, reason="spam").status_code == 200
    assert Report.objects.count() == 1
    url = f"/api/v1/engagement/course/{page.translation_key}/comments/"
    item = api_other.get(url).json()["results"][0]
    assert item["viewer"]["reported"] is True


def test_own_comment_cannot_be_reported(api, comment):
    assert report(api, comment).status_code == 403
    assert Report.objects.count() == 0


def test_anonymous_cannot_report(anon, comment):
    assert report(anon, comment).status_code in (401, 403)


@pytest.mark.parametrize("state", ["hidden", "held", "deleted"])
def test_a_comment_others_cannot_see_cannot_be_reported(api_other, comment, state):
    Comment.objects.filter(pk=comment).update(state=state, text="" if state == "deleted" else "x")
    assert report(api_other, comment).status_code == 404


@pytest.mark.parametrize("body", [{"reason": "nonsense"}, {"note": "x" * 301}])
def test_invalid_reports_are_refused(api_other, comment, body):
    assert report(api_other, comment, **body).status_code == 400


def test_many_reporters_never_hide_a_comment(api_other, anon, other, comment):
    from django.contrib.auth import get_user_model

    for n in range(5):
        user = get_user_model().objects.create_user(f"r{n}@example.com", "x-Pass-12345")
        Report.objects.create(comment_id=comment, reporter=user, reason="abuse")
    assert Comment.objects.get(pk=comment).state == "visible"


def test_throttle_scope():
    assert CommentReportThrottle.scope == "comment_report"
