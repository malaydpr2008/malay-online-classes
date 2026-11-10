"""FR-018: auth events are recorded with request metadata; admin views are read-only."""

import pytest
from allauth.account.models import EmailAddress
from allauth.mfa.totp.internal.auth import TOTP, generate_totp_secret
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, RequestFactory

from accounts import roles
from accounts.models import AuthEvent, ConsentRecord
from accounts.tests.totp import fresh_code

from .conftest import BROWSER

User = get_user_model()
pytestmark = pytest.mark.django_db
PASSWORD = "Strong-pass-2026"


def staff(email="s@x.com"):
    user = User.objects.create_user(email=email, password=PASSWORD)
    EmailAddress.objects.create(user=user, email=email, verified=True, primary=True)
    user.groups.add(Group.objects.get(name=roles.CONTENT_EDITOR))
    return user


def login(client, email, password=PASSWORD, **meta):
    return client.post(
        f"{BROWSER}/auth/login",
        {"email": email, "password": password},
        content_type="application/json",
        **meta,
    )


def test_staff_login_success_records_ip_and_user_agent():
    user = staff()
    login(Client(), user.email, HTTP_USER_AGENT="AuditTest/1.0", REMOTE_ADDR="203.0.113.7")
    event = AuthEvent.objects.filter(event="login_succeeded").get()
    assert event.actor == user and event.ip_address == "203.0.113.7"
    assert event.user_agent == "AuditTest/1.0"


def test_failed_login_is_recorded_for_known_and_unknown_emails():
    user = staff()
    login(Client(), user.email, "Wrong-pass-0000")
    login(Client(), "ghost@x.com", "Wrong-pass-0000")
    failed = AuthEvent.objects.filter(event="login_failed")
    assert {e.actor_label for e in failed} == {user.email, "ghost@x.com"}
    assert failed.get(actor_label=user.email).actor == user


def test_learner_successful_logins_are_not_recorded():
    user = User.objects.create_user(email="l@x.com", password=PASSWORD)
    EmailAddress.objects.create(user=user, email=user.email, verified=True, primary=True)
    login(Client(), user.email)
    assert not AuthEvent.objects.filter(event="login_succeeded").exists()


def test_mfa_enable_is_recorded_through_the_api(django_capture_on_commit_callbacks):
    user = staff()
    client = Client()
    login(client, user.email)
    # allauth asks for a fresh password confirmation before security changes
    reauth = client.post(
        f"{BROWSER}/auth/reauthenticate", {"password": PASSWORD}, content_type="application/json"
    )
    assert reauth.status_code == 200
    setup = client.get(f"{BROWSER}/account/authenticators/totp")
    secret = setup.json()["meta"]["secret"]
    with django_capture_on_commit_callbacks(execute=True):  # allauth signals on commit
        response = client.post(
            f"{BROWSER}/account/authenticators/totp",
            {"code": fresh_code(secret)},
            content_type="application/json",
        )
    assert response.status_code == 200, response.content[:300]
    assert AuthEvent.objects.filter(event="mfa_enabled", actor=user).exists()


def test_totp_secret_is_stored_encrypted():
    from allauth.mfa.models import Authenticator

    user = staff()
    secret = generate_totp_secret()
    TOTP.activate(user, secret)
    stored = Authenticator.objects.get(user=user, type="totp").data["secret"]
    assert stored != secret and secret not in stored


@pytest.mark.parametrize("model", [AuthEvent, ConsentRecord])
def test_audit_admins_are_read_only(model):
    superuser = User.objects.create_superuser(email="su@x.com", password=PASSWORD)
    request = RequestFactory().get("/admin/")
    request.user = superuser
    model_admin = admin.site._registry[model]
    assert not model_admin.has_add_permission(request)
    assert not model_admin.has_change_permission(request)
    assert not model_admin.has_delete_permission(request)
    assert model_admin.has_view_permission(request)
