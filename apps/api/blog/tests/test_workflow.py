"""Review before publishing (T026, FR-019, FR-020): Writers submit, Reviewers approve or reject."""

from datetime import timedelta

import pytest
from django.test import Client
from django.utils import timezone

from accounts import roles
from accounts.tests.test_admin_2fa import make_user
from blog.models import ArticlePage
from blog.tests.factories import article

pytestmark = pytest.mark.django_db


def user(role, email=None):
    return make_user(email or f"{role.replace(' ', '').lower()}@x.com", role=role)[0]


def public(slug, language="en"):
    return Client().get(f"/api/v1/blog/articles/{slug}/", {"locale": language}).status_code == 200


def submit(page, writer):
    page.save_revision(user=writer)
    workflow = page.get_workflow()
    assert workflow is not None, "articles are reviewed (the root workflow)"
    return workflow.start(page, writer)


@pytest.mark.parametrize("language", ["en", "hi"])
def test_submit_then_approve(pages, language):
    writer, reviewer = user(roles.WRITER), user(roles.REVIEWER)
    page = article("Draft", "draft-one", language=language, publish=False, owner=writer)
    state = submit(page, writer)
    assert state.status == "in_progress" and not public("draft-one", language)
    state.current_task_state.approve(user=reviewer)
    page.refresh_from_db()
    assert page.live and page.published_at is not None and public("draft-one", language)


def test_changes_requested_then_resubmitted(pages):
    writer, reviewer = user(roles.WRITER), user(roles.REVIEWER)
    page = article("Draft", "draft-one", publish=False, owner=writer)
    state = submit(page, writer)
    state.current_task_state.reject(user=reviewer, comment="Add a cover description")
    state.refresh_from_db()
    assert state.status == "needs_changes" and not public("draft-one")
    state.resume(user=writer)
    state.refresh_from_db()
    state.current_task_state.approve(user=reviewer)
    assert public("draft-one")


def test_approval_with_a_future_date_schedules(pages):
    writer, reviewer = user(roles.WRITER), user(roles.REVIEWER)
    page = article("Later", "later-one", publish=False, owner=writer)
    page.go_live_at = timezone.now() + timedelta(hours=1)
    state = submit(page, writer)
    state.current_task_state.approve(user=reviewer)
    page.refresh_from_db()
    assert not page.live and page.get_latest_revision().approved_go_live_at is not None


def test_editing_a_live_article_waits_for_approval(pages):
    writer, reviewer = user(roles.WRITER), user(roles.REVIEWER)
    page = article("Live title", "live-one", owner=writer)
    page.title = "Changed title"
    state = submit(page, writer)
    assert Client().get("/api/v1/blog/articles/live-one/").json()["title"] == "Live title"
    state.current_task_state.approve(user=reviewer)
    assert ArticlePage.objects.get(pk=page.pk).title == "Changed title"
