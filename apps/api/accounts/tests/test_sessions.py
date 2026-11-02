"""FR-019: staff sessions expire after 12 h of inactivity; learners keep 30 days."""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client

from accounts import roles

User = get_user_model()
pytestmark = pytest.mark.django_db


def session_age(client: Client) -> int:
    client.get("/api/v1/me/")  # any authenticated request refreshes the expiry
    return client.session.get_expiry_age()


def test_learner_session_lasts_30_days():
    user = User.objects.create_user(email="l@x.com", password="Strong-pass-2026")
    client = Client()
    client.force_login(user)
    assert session_age(client) == 60 * 60 * 24 * 30


def test_staff_session_idles_out_after_12_hours():
    user = User.objects.create_user(email="s@x.com", password="Strong-pass-2026")
    user.groups.add(Group.objects.get(name=roles.TEACHER))
    client = Client()
    client.force_login(user)
    assert session_age(client) == 60 * 60 * 12
