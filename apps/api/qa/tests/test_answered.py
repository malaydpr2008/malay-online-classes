"""US3: publishing a Question made from a suggestion answers it and emails once (FR-013, FR-017)."""

from unittest.mock import patch

import pytest
from django.conf import settings
from django.core import mail

from qa.models import QuestionSuggestion

from .factories import question, suggestion, translate_question

pytestmark = pytest.mark.django_db


def test_first_publish_answers_and_emails_once(pages, user, django_capture_on_commit_callbacks):
    row = suggestion(user, status="accepted")
    with django_capture_on_commit_callbacks(execute=True):
        page = question(source_suggestion=row)
    row.refresh_from_db()
    assert row.status == "answered" and row.question_id == page.pk
    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert message.to == [user.email]
    assert message.subject == f"Your question has an answer: {page.title}"
    assert f"{settings.SITE_URL}/answers/{page.slug}" in message.body
    with django_capture_on_commit_callbacks(execute=True):
        page.save_revision().publish()
        translate_question(page)
    assert len(mail.outbox) == 1


def test_hindi_email_for_a_hindi_speaker(pages, user, django_capture_on_commit_callbacks):
    user.preferred_language = "hi"
    user.save()
    row = suggestion(user)
    with django_capture_on_commit_callbacks(execute=True):
        page = question(source_suggestion=row)
    message = mail.outbox[0]
    assert "आपके सवाल का उत्तर" in message.subject
    assert f"/hi/answers/{page.slug}" in message.body


def test_a_draft_does_not_answer(pages, user, django_capture_on_commit_callbacks):
    row = suggestion(user)
    with django_capture_on_commit_callbacks(execute=True):
        question(source_suggestion=row, publish=False)
    row.refresh_from_db()
    assert row.status == "new" and mail.outbox == []


def test_withdrawn_stays_withdrawn(pages, user, django_capture_on_commit_callbacks):
    row = suggestion(user, status="withdrawn")
    with django_capture_on_commit_callbacks(execute=True):
        question(source_suggestion=row)
    row.refresh_from_db()
    assert row.status == "withdrawn" and mail.outbox == []


def test_broker_outage_never_fails_publishing(pages, user, django_capture_on_commit_callbacks):
    row = suggestion(user)
    down = patch("qa.tasks.notify_answered.delay", side_effect=ConnectionError("broker down"))
    with down, django_capture_on_commit_callbacks(execute=True):
        question(source_suggestion=row)
    row.refresh_from_db()
    assert row.status == "answered" and row.notified_at is None


def test_learner_sees_answered_with_the_link(pages, api, user):
    row = suggestion(user)
    page = question(source_suggestion=row)
    data = api.get("/api/v1/me/question-suggestions/").json()["results"][0]
    assert data["status"] == "answered"
    expected = {"slug": page.slug, "title": page.title, "path": f"/answers/{page.slug}"}
    assert data["question"] == expected
    assert QuestionSuggestion.objects.get(pk=row.pk).question_id == page.pk
