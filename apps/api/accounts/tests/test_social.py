"""US2: social sign-in. The real allauth pipeline (redirect → provider → callback → link/create)
runs end to end with the dummy provider; Google/Facebook-specific adapter logic is unit-tested.
"""

from datetime import timedelta
from types import SimpleNamespace
from urllib.parse import urlparse

import pytest
from allauth.account.models import EmailAddress
from allauth.socialaccount.models import SocialAccount
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client, RequestFactory
from django.utils import timezone

from accounts.adapters import SocialAccountAdapter
from accounts.models import AuthEvent, ConsentRecord

from .conftest import BROWSER, last_code, post, signup

User = get_user_model()
pytestmark = pytest.mark.django_db


def social_login(client: Client, uid: int, email: str = "", verified: bool = True, **extra):
    """Run the browser flow; returns the final redirect URL (the web callback page)."""
    redirect = client.post(
        f"{BROWSER}/auth/provider/redirect",
        {"provider": "dummy", "callback_url": "/auth/callback", "process": "login"},
    )
    assert redirect.status_code == 302, redirect.content[:300]
    form_url = redirect["Location"]
    assert client.get(form_url).status_code == 200
    data = {"id": uid, "email": email, **extra}
    if verified:
        data["email_verified"] = "on"
    done = client.post(form_url, data)
    assert done.status_code == 302, done.content[:300]
    return done["Location"]


def session(client: Client):
    return client.get(f"{BROWSER}/auth/session")


def test_new_social_user_is_created_signed_in_with_consent():
    client = Client()
    location = social_login(client, 101, "ravi@x.com", first_name="Ravi", last_name="Kumar")
    assert urlparse(location).path == "/auth/callback"
    assert session(client).status_code == 200
    user = User.objects.get(email="ravi@x.com")
    assert user.full_name == "Ravi Kumar"
    assert EmailAddress.objects.get(user=user).verified
    consent = ConsentRecord.objects.get(user=user)
    assert consent.source == "dummy" and consent.terms_version == "0.1"


def test_verified_email_links_to_existing_account(api):
    signup(api, email="asha@x.com")
    post(api, "/auth/email/verify", {"key": last_code()})
    existing = User.objects.get(email="asha@x.com")

    client = Client()
    social_login(client, 202, "asha@x.com")
    assert session(client).status_code == 200
    assert User.objects.filter(email="asha@x.com").count() == 1
    assert SocialAccount.objects.get(uid="202").user == existing


def test_unverified_provider_email_is_not_auto_linked(api):
    signup(api, email="meera@x.com")
    post(api, "/auth/email/verify", {"key": last_code()})

    client = Client()
    social_login(client, 303, "meera@x.com", verified=False)
    response = session(client)
    # not signed into Meera's account by an unverified claim of her email
    assert response.status_code == 401
    assert not SocialAccount.objects.filter(uid="303").exists()


def test_missing_email_requires_email_signup_step():
    client = Client()
    social_login(client, 404, "", verified=False)
    response = session(client)
    assert response.status_code == 401
    flows = {f["id"]: f for f in response.json()["data"]["flows"]}
    assert flows["provider_signup"].get("is_pending") is True
    # the user supplies an email, which must be verified by code before the account is usable
    signup_step = client.post(
        f"{BROWSER}/auth/provider/signup",
        {"email": "new404@x.com", "full_name": "Neha Singh", "accept_terms": True},
        content_type="application/json",
    )
    assert signup_step.status_code == 401
    assert any(
        f.get("is_pending")
        for f in signup_step.json()["data"]["flows"]
        if f["id"] == "verify_email"
    )


def test_provider_error_redirects_to_web_error_page():
    client = Client()
    redirect = client.post(
        f"{BROWSER}/auth/provider/redirect",
        {"provider": "dummy", "callback_url": "/auth/callback", "process": "login"},
    )
    form_url = redirect["Location"]
    # tampered state → allauth reports a login error back to the callback URL
    broken = form_url.split("state=")[0] + "state=not-a-real-state"
    response = client.post(broken, {"id": 505, "email": "e@x.com", "email_verified": "on"})
    assert response.status_code in (302, 400, 403)  # refused (403) or redirected with an error
    if response.status_code == 302:
        assert "error" in response["Location"]
    assert session(client).status_code == 401
    assert not User.objects.filter(email="e@x.com").exists()


# ── home-cloud R21: one log line per failed provider sign-in, never a secret ────────────


def run_error_hook(caplog, error, exception):
    request = RequestFactory().get(
        "/accounts/google/login/callback/?code=SECRET-CODE&state=SECRET-STATE"
    )
    provider = SimpleNamespace(id="google")
    with caplog.at_level("INFO", logger="accounts.social"):
        SocialAccountAdapter(request).on_authentication_error(
            request,
            provider,
            error=error,
            exception=exception,
            extra_context={"state": "SECRET-STATE"},
        )
    return [r for r in caplog.records if r.name == "accounts.social"]


def test_refused_token_exchange_is_logged_with_the_providers_error_word(caplog):
    from allauth.socialaccount.providers.oauth2.client import OAuth2Error

    refused = OAuth2Error(
        'Error retrieving access token: b\'{"error": "invalid_client", '
        '"error_description": "The provided client secret is invalid.", "code": "SECRET-CODE"}\''
    )
    [record] = run_error_hook(caplog, "unknown", refused)
    assert record.levelname == "WARNING"
    line = record.getMessage()
    assert "provider=google" in line and "error=unknown" in line
    assert "exception=OAuth2Error" in line and "provider_error=invalid_client" in line


def test_the_log_line_never_carries_code_state_or_provider_text(caplog):
    leaky = ValueError("access_token=SECRET-TOKEN client_secret=SECRET-KEY code=SECRET-CODE")
    [record] = run_error_hook(caplog, "unknown", leaky)
    line = record.getMessage()
    for secret in ("SECRET-TOKEN", "SECRET-KEY", "SECRET-CODE", "SECRET-STATE", "client secret"):
        assert secret not in line
    assert "provider_error=-" in line


def test_a_visitor_cancelling_is_logged_as_info_only(caplog):
    [record] = run_error_hook(caplog, "cancelled", None)
    assert record.levelname == "INFO" and "error=cancelled exception=-" in record.getMessage()


# ── Google / Facebook adapter specifics (no network) ──────────────────────────────────────


def run_populate(provider: str, extra: dict, data: dict):
    """Our populate_user on top of a stubbed base implementation (isolates our logic)."""
    from unittest import mock

    from allauth.socialaccount.adapter import DefaultSocialAccountAdapter

    request = RequestFactory().get("/")
    login = SimpleNamespace(
        account=SimpleNamespace(provider=provider, extra_data=dict(extra)),
        user=User(email="s@x.com"),
    )
    with mock.patch.object(
        DefaultSocialAccountAdapter, "populate_user", lambda self, req, sl, d: sl.user
    ):
        SocialAccountAdapter(request).populate_user(request, login, data)
    return login


def test_adapter_minimises_stored_provider_data_and_maps_name():
    extra = {
        "sub": "1",
        "email": "g@x.com",
        "name": "Gita Rao",
        "picture": "https://x/p.jpg",
        "locale": "hi",
        "hd": "corp",
    }
    login = run_populate("google", extra, {"name": "Gita Rao"})
    assert login.user.full_name == "Gita Rao"
    assert set(login.account.extra_data) == {"sub", "email", "name", "picture"}


def test_facebook_name_from_first_and_last():
    login = run_populate(
        "facebook", {"id": "9", "first_name": "Kabir"}, {"first_name": "Kabir", "last_name": "Das"}
    )
    assert login.user.full_name == "Kabir Das"


def test_social_sign_in_cancels_a_pending_deletion():
    """Edge case "signed in elsewhere": a provider sign-in also reactivates the account."""
    first = Client()
    social_login(first, 404, "nisha@x.com")
    user = User.objects.get(email="nisha@x.com")
    user.is_active = False
    user.deletion_scheduled_for = timezone.now() + timedelta(days=30)
    user.save()
    mail.outbox.clear()

    client = Client()
    social_login(client, 404, "nisha@x.com")

    assert session(client).status_code == 200
    user.refresh_from_db()
    assert user.is_active and user.deletion_scheduled_for is None
    assert AuthEvent.objects.filter(event="deletion_cancelled", actor=user).exists()
    assert [m.to for m in mail.outbox] == [["nisha@x.com"]]
