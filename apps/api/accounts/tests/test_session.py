"""GET /api/v1/me/session/: the header's sign-in check, 200 for everyone (003a)."""

import pytest
from django.test import Client

from accounts.tests.test_admin_2fa import make_user

pytestmark = pytest.mark.django_db


def test_visitor_gets_200_with_no_user():
    response = Client().get("/api/v1/me/session/")
    assert response.status_code == 200
    assert response.json() == {"user": None}
    assert "no-store" in response["Cache-Control"]


def test_signed_in_user_gets_their_summary():
    user, _ = make_user("asha@x.com")
    user.full_name = "Asha Verma"
    user.save()
    client = Client()
    client.force_login(user)
    data = client.get("/api/v1/me/session/").json()
    assert data == {"user": {"full_name": "Asha Verma", "email": "asha@x.com", "avatar_url": None}}
