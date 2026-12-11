"""Suggestions in the export, and gone with the account (FR-020, research R15)."""

import pytest

from accounts.privacy import export_payload
from qa.models import QuestionSuggestion

from .factories import question, suggestion

pytestmark = pytest.mark.django_db


def test_export_lists_suggestions_without_staff_details(pages, user):
    suggestion(user, details="My details", credit_consent=True, flagged_words=["x"])
    payload = export_payload(user)
    assert payload["format_version"] == 10
    [row] = payload["questions"]
    assert row["title"] and row["details"] == "My details" and row["show_my_name"] is True
    assert "flagged_words" not in row and "decided_by" not in row


def test_purge_removes_suggestions_and_credit(pages, user):
    row = suggestion(user, credit_consent=True)
    page = question(source_suggestion=row)
    user.delete()
    assert not QuestionSuggestion.objects.exists()
    page.refresh_from_db()
    assert page.source_suggestion_id is None
