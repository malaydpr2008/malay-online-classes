"""FR-016: staff can't switch off their own 2FA; learners can."""

import pytest
from allauth.account.models import EmailAddress
from allauth.mfa.models import Authenticator
from allauth.mfa.totp.internal.auth import TOTP, generate_totp_secret
from django.contrib.auth.models import Group
from django.test import Client

from accounts import roles
from accounts.models import User
from accounts.tests.totp import fresh_code

from .conftest import BROWSER

pytestmark = pytest.mark.django_db
PASSWORD = "Strong-pass-2026"
TOTP_URL = f"{BROWSER}/account/authenticators/totp"


def signed_in_with_totp(email: str, *role_names: str) -> tuple[Client, User]:
    user = User.objects.create_user(email=email, password=PASSWORD)
    EmailAddress.objects.create(user=user, email=email, verified=True, primary=True)
    for name in role_names:
        user.groups.add(Group.objects.get(name=name))
    secret = generate_totp_secret()
    TOTP.activate(user, secret)
    client = Client()
    login = {"email": email, "password": PASSWORD}
    client.post(f"{BROWSER}/auth/login", login, content_type="application/json")
    code = {"code": fresh_code(secret)}
    response = client.post(
        f"{BROWSER}/auth/2fa/authenticate", code, content_type="application/json"
    )
    assert response.status_code == 200
    reauth = client.post(
        f"{BROWSER}/auth/reauthenticate", {"password": PASSWORD}, content_type="application/json"
    )
    assert reauth.status_code == 200
    return client, user


def test_staff_cannot_deactivate_totp():
    client, user = signed_in_with_totp("s@x.com", roles.TEACHER)
    response = client.delete(TOTP_URL)
    assert response.status_code == 403
    assert response.json()["errors"][0]["code"] == "cannot_delete_authenticator"
    assert Authenticator.objects.filter(user=user, type="totp").exists()


def test_learner_can_deactivate_totp():
    client, user = signed_in_with_totp("l@x.com")
    assert client.delete(TOTP_URL).status_code == 200
    assert not Authenticator.objects.filter(user=user, type="totp").exists()


def test_totp_status_is_still_readable_through_the_override():
    client, _ = signed_in_with_totp("r@x.com", roles.TEACHER)
    response = client.get(TOTP_URL)
    assert response.status_code == 200
    assert response.json()["data"]["type"] == "totp"
