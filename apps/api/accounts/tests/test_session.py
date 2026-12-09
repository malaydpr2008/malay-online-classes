"""GET /api/v1/me/session/: the header's sign-in check, 200 for everyone (003a)."""

import pytest
from django.test import Client

from accounts import roles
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
    assert data == {
        "user": {
            "full_name": "Asha Verma",
            "email": "asha@x.com",
            "avatar_url": None,
            "can_admin": True,  # make_user gives the Admin role by default
            "ask_phone": True,  # no phone yet (slice 019)
        }
    }


@pytest.mark.parametrize(
    ("role", "can_admin"),
    [
        (roles.SUPER_ADMIN, True),
        (roles.ADMIN, True),
        (roles.CONTENT_EDITOR, True),
        (roles.REVIEWER, True),
        (roles.WRITER, True),
        (roles.FRONT_DESK, False),
        (roles.INSTRUCTOR, False),
        (roles.STUDENT, False),
    ],
)
def test_can_admin_follows_the_admin_access_permission(role, can_admin):
    """018b FR-001: whether the person may open the admin workspace, not merely staff."""
    user, _ = make_user(f"{role.replace(' ', '').lower()}@x.com", role=role)
    client = Client()
    client.force_login(user)
    assert client.get("/api/v1/me/session/").json()["user"]["can_admin"] is can_admin


def test_a_learner_without_roles_cannot_admin():
    user, _ = make_user("learner@x.com", staff=False)
    client = Client()
    client.force_login(user)
    assert client.get("/api/v1/me/session/").json()["user"]["can_admin"] is False
