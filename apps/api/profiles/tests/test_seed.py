"""Slice 019 T024: the demo members seed is idempotent and leaves some members without answers."""

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command

from profiles.models import ProfileAnswer
from telegram.models import TelegramAccount

pytestmark = pytest.mark.django_db


def test_seed_profiles_makes_40_members_once():
    call_command("seed_profiles")
    members = get_user_model().objects.filter(email__startswith="member-")
    assert members.count() == 40
    assert members.filter(phone="").count() == 5
    answers = ProfileAnswer.objects.count()
    assert answers > 0
    assert TelegramAccount.objects.count() == 10
    call_command("seed_profiles")
    assert members.count() == 40
    assert ProfileAnswer.objects.count() == answers
    assert TelegramAccount.objects.count() == 10


def test_seed_profiles_volume():
    call_command("seed_profiles", volume=30)
    assert get_user_model().objects.filter(email__startswith="member-v").count() == 30
