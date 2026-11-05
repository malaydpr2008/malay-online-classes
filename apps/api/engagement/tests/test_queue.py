"""The moderation queue (FR-017 to FR-022, roadmap: a reported comment appears in the queue)."""

import re

import pytest
from auditlog.models import LogEntry
from django.contrib.contenttypes.models import ContentType

from accounts import roles
from cms.models import SiteSettings
from cms.tests.factories import staff_client
from courses.models import CoursePage
from courses.tests.factories import course, site
from engagement import services
from engagement.errors import EngagementError
from engagement.models import Comment, Report
from engagement.selectors import queue

pytestmark = pytest.mark.django_db

QUEUE = "/cms-admin/snippets/engagement/commentforreview/"


@pytest.fixture
def page():
    site()
    return course(chapters=1, lessons=1, resource_lesson=False)


@pytest.fixture
def ref(page):
    return {"content_type": ContentType.objects.get_for_model(CoursePage), "object_id": page.pk}


def url(page):
    return f"/api/v1/engagement/course/{page.translation_key}/comments/"


def post(client, page, text="Fine text"):
    return client.post(url(page), {"text": text}, format="json").json()


def reported(ref, author, reporter, text="Rude text"):
    comment = Comment.objects.create(author=author, text=text, **ref)
    Report.objects.create(comment=comment, reporter=reporter, reason="abuse")
    return comment


def test_a_listed_word_waits_hidden_with_its_words_recorded(api, anon, page):
    body = post(api, page, "you bitch")
    assert body["status"] == "held"
    row = Comment.objects.get(pk=body["id"])
    assert row.held_reason == "profanity" and row.flagged_words == ["bitch"]
    assert anon.get(url(page)).json()["results"] == []
    assert api.get(url(page)).json()["results"][0]["status"] == "held"
    assert row.pk in {comment.pk for comment in queue()}


def test_editing_a_clean_comment_to_a_listed_word_holds_it(api, anon, page):
    pk = post(api, page)["id"]
    body = api.patch(f"/api/v1/comments/{pk}/", {"text": "you bitch"}, format="json").json()
    assert body["status"] == "held"
    assert anon.get(url(page)).json()["results"] == []


def test_cleaning_up_a_held_comment_releases_it(api, anon, page):
    pk = post(api, page, "you bitch")["id"]
    body = api.patch(f"/api/v1/comments/{pk}/", {"text": "you are kind"}, format="json").json()
    assert body["status"] == "visible"
    assert Comment.objects.get(pk=pk).flagged_words == []
    assert anon.get(url(page)).json()["results"][0]["id"] == pk


def test_the_list_is_read_from_settings_without_a_deployment(api, page):
    settings = SiteSettings.load()
    settings.blocked_words = "pineapple\n"
    settings.save()
    assert post(api, page, "I love pineapple")["status"] == "held"
    assert post(api, page, "you bitch")["status"] == "visible"


def test_pre_moderation_is_off_by_default(api, page):
    assert SiteSettings.load().premoderate_new_accounts is False
    assert post(api, page)["status"] == "visible"


def test_pre_moderation_holds_accounts_under_24_hours(api, learner, page):
    from datetime import timedelta

    from django.utils import timezone

    settings = SiteSettings.load()
    settings.premoderate_new_accounts = True
    settings.save()
    body = post(api, page, "Hello there")
    assert body["status"] == "held"
    row = Comment.objects.get(pk=body["id"])
    assert row.held_reason == "new_account"
    # An edit can't lift this hold
    edited = api.patch(f"/api/v1/comments/{row.pk}/", {"text": "Hello"}, format="json").json()
    assert edited["status"] == "held"
    learner.date_joined = timezone.now() - timedelta(hours=25)
    learner.save()
    assert post(api, page, "A day later")["status"] == "visible"


def test_a_reported_comment_is_in_the_queue_and_approval_clears_it(ref, learner, other):
    comment = reported(ref, learner, other)
    assert [item.pk for item in queue()] == [comment.pk]
    assert services.approve(comment.pk, other) is True
    assert list(queue()) == []
    comment.refresh_from_db()
    assert comment.state == "visible" and comment.reviewed_by == other
    assert Report.objects.get().closed_at is not None


def test_hide_removes_from_public_view_and_keeps_it_for_the_author(api, anon, page, learner, other):
    pk = post(api, page)["id"]
    assert services.hide(pk, other) is True
    assert anon.get(url(page)).json()["results"] == []
    assert api.get(url(page)).json()["results"][0]["status"] == "hidden"
    assert list(queue()) == []


def test_approve_restores_a_hidden_comment(api, anon, page, other):
    pk = post(api, page)["id"]
    services.hide(pk, other)
    assert services.approve(pk, other) is True
    assert anon.get(url(page)).json()["results"][0]["id"] == pk


def test_the_second_moderator_is_told_it_was_handled(ref, learner, other):
    comment = reported(ref, learner, other)
    assert services.approve(comment.pk, other) is True
    assert services.approve(comment.pk, other) is False
    assert services.hide(comment.pk, other) is True
    assert services.hide(comment.pk, other) is False


def test_someone_whose_report_was_closed_cannot_reopen_the_item(ref, learner, other, api):
    comment = reported(ref, other, learner)
    services.approve(comment.pk, other)
    response = api.post(f"/api/v1/comments/{comment.pk}/report/", {"reason": "spam"}, format="json")
    assert response.status_code == 200
    assert list(queue()) == []


def test_author_delete_closes_the_item(api, api_other, page, learner, other):
    pk = post(api, page)["id"]
    api_other.post(f"/api/v1/comments/{pk}/report/", {"reason": "spam"}, format="json")
    assert api.delete(f"/api/v1/comments/{pk}/").status_code == 204
    assert list(queue()) == []


def test_audit_log_records_the_decision_without_the_text(ref, learner, other):
    comment = reported(ref, learner, other, text="Very private words")
    services.hide(comment.pk, other)
    entries = LogEntry.objects.get_for_object(comment)
    assert any("state" in (entry.changes_dict or {}) for entry in entries)
    for entry in entries:
        assert "Very private words" not in f"{entry.object_repr} {entry.changes}"


def test_hide_refuses_unknown_comment_quietly(other):
    with pytest.raises(EngagementError):
        services.hide_or_raise(999_999, other)


def test_reviewer_sees_the_queue_with_its_context(ref, learner, other):
    reported(ref, learner, other, text="Queue me please")
    client = staff_client("reviewer@example.com", roles.REVIEWER)
    response = client.get(QUEUE)
    assert response.status_code == 200
    html = response.content.decode()
    assert "Queue me please" in html
    assert "Abuse or harassment" in html
    assert "learner@example.com" in html


def test_menu_shows_the_open_count(ref, learner, other):
    reported(ref, learner, other)
    client = staff_client("reviewer2@example.com", roles.REVIEWER)
    html = client.get("/cms-admin/").content.decode()
    assert re.search(r"Comments to review \(1\)", html)


def test_filters_by_reason(ref, learner, other):
    reported(ref, learner, other, text="Reported one")
    Comment.objects.create(
        author=learner, text="Held one", state="held", held_reason="profanity", **ref
    )
    Comment.objects.create(author=learner, text="Hidden one", state="hidden", **ref)
    client = staff_client("reviewer3@example.com", roles.REVIEWER)
    everything = client.get(QUEUE).content.decode()
    assert "Reported one" in everything and "Held one" in everything
    assert "Hidden one" not in everything
    held = client.get(QUEUE, {"reason": "profanity"}).content.decode()
    assert "Held one" in held and "Reported one" not in held
    hidden = client.get(QUEUE, {"reason": "hidden"}).content.decode()
    assert "Hidden one" in hidden and "Held one" not in hidden


def test_bulk_actions_work_from_the_admin(ref, learner, other):
    first = reported(ref, learner, other, text="First")
    second = Comment.objects.create(author=learner, text="Second", state="held", **ref)
    client = staff_client("reviewer4@example.com", roles.REVIEWER)
    base = "/cms-admin/bulk/engagement/commentforreview/hide/"
    params = f"?id={first.pk}&id={second.pk}&next={QUEUE}"
    assert client.get(base + params).status_code == 200
    assert client.post(base + params).status_code == 302
    first.refresh_from_db()
    second.refresh_from_db()
    assert (first.state, second.state) == ("hidden", "hidden")
    approve = f"/cms-admin/bulk/engagement/commentforreview/approve/?id={first.pk}&next={QUEUE}"
    assert client.post(approve).status_code == 302
    first.refresh_from_db()
    assert first.state == "visible"


@pytest.mark.parametrize("role", [roles.CONTENT_EDITOR, roles.INSTRUCTOR])
def test_others_cannot_open_the_queue_or_its_actions(ref, learner, other, role):
    comment = reported(ref, learner, other)
    client = staff_client(f"{role.lower().replace(' ', '')}@example.com", role)
    assert client.get(QUEUE).status_code in (302, 403)
    action = f"/cms-admin/bulk/engagement/commentforreview/hide/?id={comment.pk}&next={QUEUE}"
    client.post(action)
    comment.refresh_from_db()
    assert comment.state == "visible"


def test_staff_without_2fa_are_turned_away():
    from django.test import Client

    from cms.tests.factories import make_user

    user, _ = make_user("no2fa@example.com", totp=False, role=roles.REVIEWER)
    client = Client()
    client.force_login(user)
    response = client.get(QUEUE)
    assert response.status_code == 302
    assert QUEUE not in response["Location"].split("?")[0]


def test_comments_cannot_be_added_or_edited_in_the_admin(ref, learner, other):
    comment = reported(ref, learner, other)
    client = staff_client("reviewer5@example.com", roles.REVIEWER)
    assert client.get(f"{QUEUE}edit/{comment.pk}/").status_code in (302, 403)
    assert client.get(f"{QUEUE}add/").status_code in (302, 403)
