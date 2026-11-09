"""Slice 009 FR-001: UPI settings, their validation and the audit trail (constitution VI)."""

import pytest
from auditlog.context import set_actor
from auditlog.models import LogEntry
from django.core.exceptions import ValidationError

from accounts.models import User
from cms.models import UPI_NOTE_DEFAULT, SiteSettings

pytestmark = pytest.mark.django_db


def test_defaults():
    settings = SiteSettings.load()
    assert settings.upi_note == UPI_NOTE_DEFAULT
    assert settings.upi_payee_name == ""
    assert settings.upi_prefill_amounts is False


@pytest.mark.parametrize("note", ["Donation to MOC", "Thanks, a lot - 2026.", ""])
def test_note_accepts_plain_text(note):
    settings = SiteSettings.load()
    settings.upi_note = note
    settings.full_clean()


@pytest.mark.parametrize("note", ["Donation & thanks", "दान", "50% off", "a\nb"])
def test_note_rejects_characters_some_apps_refuse(note):
    settings = SiteSettings.load()
    settings.upi_note = note
    with pytest.raises(ValidationError):
        settings.full_clean()


def test_changing_the_upi_id_is_audited_with_the_actor():
    admin = User.objects.create_user(email="owner@example.com", password="x")
    settings = SiteSettings.load()
    with set_actor(admin):
        settings.upi_vpa = "new@okbank"
        settings.save()
    entry = LogEntry.objects.get_for_object(settings).latest("timestamp")
    assert entry.actor == admin
    assert "upi_vpa" in entry.changes_dict
    assert entry.changes_dict["upi_vpa"][1] == "new@okbank"


def test_other_settings_are_not_audited():
    settings = SiteSettings.load()
    before = LogEntry.objects.get_for_object(settings).count()
    settings.like_threshold = 30
    settings.save()
    assert LogEntry.objects.get_for_object(settings).count() == before
