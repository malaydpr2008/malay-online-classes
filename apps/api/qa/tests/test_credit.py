"""Asker credit only with consent, as "Priya S.", gone when withdrawn or the account goes (R8)."""

import pytest

from .factories import learner, question, suggestion

pytestmark = pytest.mark.django_db


def asked_by(anon, page):
    return anon.get(f"/api/v1/questions/{page.slug}/").json()["asked_by"]


def test_no_credit_without_consent(pages, anon, user):
    page = question(source_suggestion=suggestion(user))
    assert asked_by(anon, page) is None


def test_credit_with_consent_is_a_short_name(pages, anon, user):
    row = suggestion(user, credit_consent=True)
    page = question(source_suggestion=row)
    assert asked_by(anon, page) == "Priya S."
    row.credit_consent = False
    row.save()
    assert asked_by(anon, page) is None


def test_inactive_or_deleted_account_drops_credit(pages, anon):
    person = learner("asha@example.com", "Asha Verma")
    page = question(source_suggestion=suggestion(person, credit_consent=True))
    person.is_active = False
    person.save()
    assert asked_by(anon, page) is None
    person.delete()
    page.refresh_from_db()
    assert page.source_suggestion_id is None
    assert asked_by(anon, page) is None
