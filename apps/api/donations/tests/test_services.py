"""Slice 009 US4: the review rules (research R9) and their audit trail."""

import pytest
from auditlog.context import set_actor
from auditlog.models import LogEntry
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from donations import services
from donations.models import DonationIntent

pytestmark = pytest.mark.django_db


@pytest.fixture
def admin():
    return get_user_model().objects.create_user(email="admin@example.com", password="x")


def report(**fields):
    values = {"name": "Asha", "message": "Thanks", "show_on_wall": True, **fields}
    return DonationIntent.objects.create(**values)


def test_verify_is_idempotent_and_can_correct_the_amount(admin):
    intent = report(amount_paise=50000)
    first = services.verify(intent.pk, admin)
    stamp = first.verified_at
    assert stamp is not None and first.verified_by == admin
    again = services.verify(intent.pk, admin, amount_paise=45000)
    assert again.verified_at == stamp and again.amount_paise == 45000


def test_verify_refuses_an_impossible_amount(admin):
    intent = report()
    with pytest.raises(ValidationError):
        services.verify(intent.pk, admin, amount_paise=50)


@pytest.mark.parametrize(("show", "name"), [(False, "Asha"), (True, ""), (True, "   ")])
def test_only_opted_in_named_reports_can_go_on_the_wall(admin, show, name):
    intent = report(show_on_wall=show, name=name)
    with pytest.raises(services.NotEligibleForWall):
        services.approve_for_wall(intent.pk, admin)
    intent.refresh_from_db()
    assert intent.wall_approved_at is None


def test_approve_and_remove(admin):
    intent = report()
    approved = services.approve_for_wall(intent.pk, admin)
    assert approved.on_wall and approved.wall_approved_by == admin
    removed = services.remove_from_wall(intent.pk, admin)
    assert not removed.on_wall and removed.wall_approved_by is None


def test_decisions_are_audited_with_the_actor(admin):
    intent = report(amount_paise=10000)
    with set_actor(admin):
        services.verify(intent.pk, admin, amount_paise=12000)
        services.approve_for_wall(intent.pk, admin)
    entries = LogEntry.objects.get_for_object(intent)
    changed = set().union(*(entry.changes_dict.keys() for entry in entries))
    assert {"verified_at", "amount_paise", "wall_approved_at"} <= changed
    updates = [entry for entry in entries if entry.action == LogEntry.Action.UPDATE]
    assert updates and all(
        entry.actor == admin for entry in updates
    )  # the report itself is anonymous
    # the donor's words never go into the log
    logged = {key for entry in entries for key in entry.changes_dict}
    assert "name" not in logged and "message" not in logged
