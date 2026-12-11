"""Comments, likes and reports in the export and at deletion (FR-026, research R16)."""

import pytest
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from accounts.privacy import export_payload, purge_deleted_accounts
from courses.models import CoursePage
from courses.tests.factories import course, site
from engagement.models import Comment, Like, Report

pytestmark = pytest.mark.django_db


@pytest.fixture
def page():
    site()
    return course(chapters=1, lessons=1, resource_lesson=False)


@pytest.fixture
def ref(page):
    return {"content_type": ContentType.objects.get_for_model(CoursePage), "object_id": page.pk}


def url(page):
    return f"/api/v1/engagement/course/{page.translation_key}/comments/"


def schedule_purge(user):
    user.is_active = False
    user.deletion_scheduled_for = timezone.now()
    user.save()


def test_export_contains_comments_likes_and_reports(page, ref, learner, other):
    theirs = Comment.objects.create(author=other, text="Theirs", **ref)
    Comment.objects.create(author=learner, text="My words", **ref)
    Like.objects.create(user=learner, **ref)
    Report.objects.create(comment=theirs, reporter=learner, reason="spam", note="Junk")
    payload = export_payload(learner)
    assert payload["format_version"] == 10
    section = payload["engagement"]
    assert section["comments"][0]["text"] == "My words"
    assert section["comments"][0]["on"] == page.title
    assert section["likes"][0]["on"] == page.title
    assert section["reports"][0]["note"] == "Junk"
    assert "Theirs" not in str(section["comments"])


def test_grace_period_hides_comments_and_cancelling_restores_them(anon, page, ref, other):
    Comment.objects.create(author=other, text="Mine", **ref)
    schedule_purge(other)
    assert anon.get(url(page)).json()["results"] == []
    other.is_active = True
    other.deletion_scheduled_for = None
    other.save()
    assert anon.get(url(page)).json()["results"][0]["text"] == "Mine"


def test_purge_removes_everything_of_theirs(anon, page, ref, learner, other):
    theirs = Comment.objects.create(author=other, text="Theirs", **ref)
    Comment.objects.create(author=learner, text="My words", **ref)
    Like.objects.create(user=learner, **ref)
    Report.objects.create(comment=theirs, reporter=learner, reason="spam")
    schedule_purge(learner)
    assert purge_deleted_accounts() == 1
    assert list(Comment.objects.values_list("text", flat=True)) == ["Theirs"]
    assert Like.objects.count() == 0 and Report.objects.count() == 0


def test_purge_leaves_a_placeholder_for_others_replies(anon, page, ref, learner, other):
    top = Comment.objects.create(author=learner, text="Private words", **ref)
    Comment.objects.create(author=other, text="A reply", parent=top, **ref)
    schedule_purge(learner)
    purge_deleted_accounts()
    top.refresh_from_db()
    assert top.text == "" and top.author is None and top.state == "deleted"
    item = anon.get(url(page)).json()["results"][0]
    assert item["status"] == "placeholder_deleted" and item["text"] is None
    assert item["replies"][0]["text"] == "A reply"


def test_purge_of_someone_who_replied_to_themselves(page, ref, learner):
    top = Comment.objects.create(author=learner, text="Top", **ref)
    Comment.objects.create(author=learner, text="Reply", parent=top, **ref)
    schedule_purge(learner)
    purge_deleted_accounts()
    assert Comment.objects.count() == 0


def test_a_purged_reply_under_someone_elses_comment_goes(anon, page, ref, learner, other):
    top = Comment.objects.create(author=other, text="Top", **ref)
    Comment.objects.create(author=learner, text="Reply", parent=top, **ref)
    schedule_purge(learner)
    purge_deleted_accounts()
    item = anon.get(url(page)).json()["results"][0]
    assert item["text"] == "Top" and item["replies"] == []


def test_deleting_a_user_in_the_admin_erases_text_too(page, ref, learner, other):
    top = Comment.objects.create(author=learner, text="Private words", **ref)
    Comment.objects.create(author=other, text="A reply", parent=top, **ref)
    learner.delete()
    top.refresh_from_db()
    assert top.text == "" and top.state == "deleted"
