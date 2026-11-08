"""US3: staff work the suggestion queue (FR-011, FR-012, FR-024; contracts/permissions.md)."""

import pytest
from auditlog.models import LogEntry
from django.urls import reverse

from accounts import roles
from accounts.tests.test_admin_2fa import PASSWORD, make_user
from cms.tests.factories import staff_client
from courses.tests.factories import subject
from qa import errors, services
from qa.models import QuestionPage

from .factories import question, suggestion

pytestmark = pytest.mark.django_db
LIST = "wagtailsnippets_qa_questionsuggestion:list"


def decide_url(row):
    return reverse("wagtailsnippets_qa_questionsuggestion:edit", args=[row.pk])


@pytest.fixture
def editor(pages):
    return staff_client("editor@x.com", roles.CONTENT_EDITOR)


@pytest.mark.parametrize("role", [roles.CONTENT_EDITOR, roles.REVIEWER, roles.ADMIN])
def test_staff_roles_see_the_queue(pages, role):
    row = suggestion()
    client = staff_client(f"{role.split()[0].lower()}@x.com", role)
    page = client.get(reverse(LIST))
    assert page.status_code == 200 and row.title in page.content.decode()
    assert client.get(decide_url(row)).status_code == 200


def test_other_roles_are_refused(pages):
    row = suggestion()
    client = staff_client("teacher@x.com", roles.INSTRUCTOR)
    assert client.get(reverse(LIST)).status_code in (302, 403)
    assert client.post(decide_url(row), {"action": "accept"}).status_code in (302, 403)
    row.refresh_from_db()
    assert row.status == "new"


def test_queue_needs_the_2fa_session(pages, client):
    make_user("no2fa@x.com", role=roles.CONTENT_EDITOR)
    client.login(email="no2fa@x.com", password=PASSWORD)  # no TOTP used this session
    assert client.get(reverse(LIST)).status_code in (302, 403)


def test_default_list_shows_open_items_only(pages, editor):
    open_row = suggestion(title="An open question about maths")
    done = suggestion(title="A declined question about maths", status="declined")
    html = editor.get(reverse(LIST)).content.decode()
    assert open_row.title in html and done.title not in html
    html = editor.get(reverse(LIST), {"status": "declined"}).content.decode()
    assert done.title in html


def test_accept_then_decline_with_reason_and_link(pages, editor):
    row = suggestion()
    existing = question()
    editor.post(decide_url(row), {"action": "accept"})
    row.refresh_from_db()
    assert row.status == "accepted" and row.decided_by is not None
    response = editor.post(decide_url(row), {"action": "decline", "reason": ""})
    assert response.status_code == 200 and "required" in response.content.decode()
    editor.post(decide_url(row), {"action": "decline", "reason": "duplicate",
                                  "note": "Watch this", "question": existing.pk})  # fmt: skip
    row.refresh_from_db()
    assert (row.status, row.decline_reason, row.staff_note) == (
        "declined",
        "duplicate",
        "Watch this",
    )
    assert row.question_id == existing.pk


def test_reopen_clears_the_decision(pages, editor):
    row = suggestion(status="declined", decline_reason="unclear", staff_note="?")
    editor.post(decide_url(row), {"action": "reopen"})
    row.refresh_from_db()
    assert (row.status, row.decline_reason, row.staff_note) == ("new", "", "")


@pytest.mark.parametrize(
    ("status", "action"),
    [("withdrawn", services.accept), ("answered", services.accept), ("new", services.reopen),
     ("accepted", services.accept)],
)  # fmt: skip
def test_refused_transitions(pages, status, action):
    row = suggestion(status=status)
    with pytest.raises(errors.QaError):
        action(row.pk, row.user)


def test_second_decision_is_told_it_was_handled(pages, editor):
    row = suggestion()
    services.decline(row.pk, row.user, "unclear")
    response = editor.post(decide_url(row), {"action": "accept"}, follow=True)
    assert "already handled" in response.content.decode()


def test_create_question_makes_a_prefilled_draft_once(pages, editor):
    row = suggestion(details="Like 1/2 + 1/3, please.", subject=subject())
    response = editor.post(decide_url(row), {"action": "create"})
    page = QuestionPage.objects.get(source_suggestion=row)
    assert response.status_code == 302 and str(page.pk) in response["Location"]
    assert (page.title, page.question, page.live) == (row.title, row.details, False)
    assert page.subject_id == row.subject_id
    row.refresh_from_db()
    assert row.status == "accepted"
    editor.post(decide_url(row), {"action": "create"})
    assert QuestionPage.objects.filter(source_suggestion=row).count() == 1


def test_decisions_are_audited_without_text(pages, editor):
    row = suggestion(details="Private details")
    editor.post(decide_url(row), {"action": "accept"})
    entries = LogEntry.objects.get_for_object(row)
    changes = " ".join(str(entry.changes) for entry in entries)
    assert "accepted" in changes
    assert row.title not in changes and "Private details" not in changes


def test_menu_shows_the_open_count(pages, editor):
    suggestion()
    suggestion(title="Another open question here")
    suggestion(title="A finished question here", status="answered")
    html = editor.get("/cms-admin/").content.decode()
    assert "Suggested questions (2)" in html
