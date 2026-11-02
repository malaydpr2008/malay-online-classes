"""FR-003: Content Editors' changes go live only after a Reviewer (or Admin) approves them."""

import pytest
from django.test import Client

from accounts import roles
from accounts.tests.test_admin_2fa import make_user

from .factories import build_site, hero

pytestmark = pytest.mark.django_db


def live_title() -> str:
    data = Client().get("/api/v1/cms/pages/resolve/", {"path": "/"}).json()
    return data["body"][0]["value"]["title"]


@pytest.fixture
def scheduled(monkeypatch):
    calls: list[int] = []
    monkeypatch.setattr("cms.signals.revalidate.schedule", lambda: calls.append(1))
    return calls


def test_editor_submits_reviewer_approves_and_the_site_is_told(scheduled):
    home = build_site()["home"]
    editor, _ = make_user("editor@x.com", role=roles.CONTENT_EDITOR)
    reviewer, _ = make_user("reviewer@x.com", role=roles.REVIEWER)
    scheduled.clear()  # publishes made while building the site

    home.body = [hero("Draft by the editor")]
    home.save_revision(user=editor)
    workflow = home.get_workflow()
    assert workflow is not None and workflow.name == "Review before publishing"
    state = workflow.start(home, editor)
    assert live_title() == "Learn for free"  # nothing is live yet
    assert scheduled == []

    task_state = state.current_task_state
    assert {g.name for g in task_state.task.specific.groups.all()} == {roles.REVIEWER, roles.ADMIN}
    assert task_state.task.specific.user_can_access_editor(home, reviewer)
    task_state.approve(user=reviewer)

    assert live_title() == "Draft by the editor"
    assert scheduled  # publish → website revalidation


def test_editor_cannot_approve_their_own_submission():
    home = build_site()["home"]
    editor, _ = make_user("editor@x.com", role=roles.CONTENT_EDITOR)
    home.save_revision(user=editor)
    state = home.get_workflow().start(home, editor)
    actions = state.current_task_state.task.specific.get_actions(home, editor)
    assert actions == []
