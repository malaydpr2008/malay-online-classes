"""Slice 001 data model rules (specs/001-accounts-auth/data-model.md)."""

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils import timezone

from accounts.models import AppendOnlyError, AuthEvent, ConsentRecord, DataExport

User = get_user_model()
pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    return User.objects.create_user(email="m@x.com", password="pw-123456789")


def test_consent_record_is_append_only(user):
    record = ConsentRecord.objects.create(
        user=user,
        purpose="account",
        terms_version="0.1",
        privacy_version="0.1",
        source="email_signup",
    )
    record.terms_version = "9.9"
    with pytest.raises(AppendOnlyError):
        record.save()
    with pytest.raises(AppendOnlyError):
        record.delete()
    with pytest.raises(AppendOnlyError):
        ConsentRecord.objects.filter(pk=record.pk).update(terms_version="9.9")


def test_auth_event_is_append_only(user):
    event = AuthEvent.objects.create(event="login_succeeded", actor=user, actor_label=user.email)
    with pytest.raises(AppendOnlyError):
        event.save()
    with pytest.raises(AppendOnlyError):
        event.delete()
    with pytest.raises(AppendOnlyError):
        AuthEvent.objects.all().delete()


def test_consent_records_are_removed_with_the_user(user):
    ConsentRecord.objects.create(
        user=user, purpose="account", terms_version="0.1", privacy_version="0.1", source="google"
    )
    user.delete()
    assert ConsentRecord.objects.count() == 0


def test_auth_events_survive_user_deletion_without_link(user):
    AuthEvent.objects.create(event="login_succeeded", actor=user, actor_label=user.email)
    user.delete()
    event = AuthEvent.objects.get()
    assert event.actor is None


def test_data_export_expires_24h_after_ready(user):
    export = DataExport.objects.create(user=user)
    assert export.status == "pending" and export.expires_at is None
    export.mark_ready("exports/x.json")
    assert export.status == "ready"
    assert export.expires_at is not None
    assert (
        timedelta(hours=23, minutes=59) < export.expires_at - timezone.now() <= timedelta(hours=24)
    )
    assert not export.is_expired()


def test_deletion_schedule_requires_inactive_account(user):
    user.deletion_scheduled_for = timezone.now() + timedelta(days=30)
    with pytest.raises(ValidationError):
        user.full_clean()
    user.is_active = False
    user.full_clean()
