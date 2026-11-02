"""US1: email sign-up with code, sign-in/out, reset by code (headless browser API)."""

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache

from accounts.models import ConsentRecord

from .conftest import BROWSER, last_code, post, signup

User = get_user_model()
pytestmark = pytest.mark.django_db
PASSWORD = "Strong-pass-2026"


def pending_flow(response) -> str | None:
    flows = response.json().get("data", {}).get("flows", [])
    return next((f["id"] for f in flows if f.get("is_pending")), None)


def test_signup_sends_code_and_requires_verification(api):
    response = signup(api)
    assert response.status_code == 401  # not signed in yet: verification pending
    assert pending_flow(response) == "verify_email"
    user = User.objects.get(email="new@x.com")
    assert user.full_name == "Asha Verma"
    assert not EmailAddress.objects.get(user=user).verified
    assert len(mail.outbox) == 1 and len(last_code()) == 6


@pytest.mark.parametrize("missing", ["full_name", "accept_terms"])
def test_signup_requires_name_and_terms(api, missing):
    payload = {"email": "a@x.com", "password": PASSWORD, "full_name": "A", "accept_terms": True}
    payload.pop(missing)
    response = post(api, "/auth/signup", payload)
    assert response.status_code == 400
    assert not User.objects.filter(email="a@x.com").exists()


def test_signup_rejects_weak_password(api):
    response = signup(api, password="1234567890")
    assert response.status_code == 400


def test_verify_code_signs_user_in_and_records_consent(api):
    signup(api)
    response = post(api, "/auth/email/verify", {"key": last_code()})
    assert response.status_code == 200
    assert response.json()["meta"]["is_authenticated"] is True
    user = User.objects.get(email="new@x.com")
    assert EmailAddress.objects.get(user=user).verified
    consent = ConsentRecord.objects.get(user=user)
    assert (consent.source, consent.terms_version, consent.privacy_version) == (
        "email_signup",
        "0.1",
        "0.1",
    )


def test_hindi_signup_gets_hindi_email_and_language(api):
    signup(api, HTTP_ACCEPT_LANGUAGE="hi")
    assert "सत्यापन" in mail.outbox[-1].subject
    assert User.objects.get(email="new@x.com").preferred_language == "hi"


def test_wrong_code_is_rejected_and_invalidated_after_five_attempts(api):
    signup(api)
    good = last_code()
    for _ in range(5):
        response = post(
            api, "/auth/email/verify", {"key": "000000" if good != "000000" else "111111"}
        )
        assert response.status_code in (400, 409)
    response = post(api, "/auth/email/verify", {"key": good})
    assert response.status_code != 200  # too many attempts: the code no longer works


def test_login_is_case_insensitive_and_logout_works(api):
    signup(api)
    post(api, "/auth/email/verify", {"key": last_code()})
    api.delete(f"{BROWSER}/auth/session")
    response = post(api, "/auth/login", {"email": "NEW@X.COM", "password": PASSWORD})
    assert response.status_code == 200
    assert api.get(f"{BROWSER}/auth/session").status_code == 200
    assert api.delete(f"{BROWSER}/auth/session").status_code == 401
    assert api.get(f"{BROWSER}/auth/session").status_code == 401


def test_password_reset_by_code(api):
    signup(api)
    post(api, "/auth/email/verify", {"key": last_code()})
    other_device = type(api)()
    post(other_device, "/auth/login", {"email": "new@x.com", "password": PASSWORD})
    api.delete(f"{BROWSER}/auth/session")

    request = post(api, "/auth/password/request", {"email": "new@x.com"})
    assert pending_flow(request) == "password_reset_by_code"
    code = last_code()
    response = post(api, "/auth/password/reset", {"key": code, "password": "Another-strong-2026"})
    assert response.status_code == 200  # ACCOUNT_LOGIN_ON_PASSWORD_RESET: signed in right away
    assert response.json()["meta"]["is_authenticated"] is True
    api.delete(f"{BROWSER}/auth/session")
    login = post(api, "/auth/login", {"email": "new@x.com", "password": "Another-strong-2026"})
    assert login.status_code == 200
    # the other device's session was revoked by the password change
    assert other_device.get(f"{BROWSER}/auth/session").status_code == 401


def test_unverified_user_cannot_sign_in_fully(api):
    signup(api)
    api.delete(f"{BROWSER}/auth/session")
    cache.clear()  # a minute later: signing in re-sends the code (limited to one per minute)
    response = post(api, "/auth/login", {"email": "new@x.com", "password": PASSWORD})
    assert response.status_code == 401
    assert pending_flow(response) == "verify_email"
