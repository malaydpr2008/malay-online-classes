"""Slice 026g US4: blocked, deleted and unverified accounts; sign-out (T031, T033 server side)."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.core import mail
from django.test import Client
from django.utils import timezone

from .conftest import BROWSER
from .oidc_helpers import (
    LOGOUT,
    authorize_url,
    code_for,
    exchange,
    make_site,
    member,
    userinfo,
)

pytestmark = pytest.mark.django_db


def test_a_blocked_member_is_not_signed_in_to_any_site(client: Client):
    make_site()
    user = member()
    client.force_login(user)
    user.is_active = False
    user.save()
    response = client.get(authorize_url())
    # the session no longer counts: the visitor is sent to sign in, and no site gets a code
    assert response.status_code == 302
    assert "code=" not in response["Location"]


def test_tokens_stop_working_once_the_member_is_blocked(client: Client):
    make_site()
    user = member()
    client.force_login(user)
    body = exchange(Client(), code_for(client)).json()
    user.is_active = False
    user.save()
    assert userinfo(Client(), body["access_token"]).status_code in (401, 403)


def test_grace_period_sign_in_cancels_the_deletion(client: Client):
    make_site()
    user = member()
    user.is_active = False
    user.deletion_scheduled_for = timezone.now() + timedelta(days=20)
    user.save()
    client.get(authorize_url())  # the visitor arrives from the site
    response = client.post(
        f"{BROWSER}/auth/login",
        {"email": "asha@x.com", "password": "Strong-pass-2026"},
        content_type="application/json",
    )
    assert response.status_code == 200, response.content
    user.refresh_from_db()
    assert user.is_active and user.deletion_scheduled_for is None
    assert any("asha@x.com" in m.to for m in mail.outbox)
    assert code_for(client)  # and the site now gets its code


def test_an_unverified_member_can_not_finish_signing_in(client: Client):
    make_site()
    member(verified=False)
    client.get(authorize_url())
    response = client.post(
        f"{BROWSER}/auth/login",
        {"email": "asha@x.com", "password": "Strong-pass-2026"},
        content_type="application/json",
    )
    assert response.status_code == 401  # a pending verify_email flow, not a session
    assert client.get(authorize_url())["Location"].startswith("/auth/login")


def test_sign_out_asks_about_the_main_site_in_the_members_language(client: Client):
    make_site()
    user = member(preferred_language="hi")
    client.force_login(user)
    page = client.get(f"/identity/o/logout?client_id=community&post_logout_redirect_uri={LOGOUT}")
    assert page.status_code == 200
    text = page.content.decode()
    assert "मलय ऑनलाइन क्लासेस से भी साइन आउट करें?" in text
    english = client.get(
        f"/identity/o/logout?client_id=community&post_logout_redirect_uri={LOGOUT}&ui_locales=en"
    )
    assert "Also sign out of Malay Online Classes?" in english.content.decode()


@pytest.mark.parametrize(("action", "still_signed_in"), [("logout", False), ("stay", True)])
def test_both_answers_return_to_the_site(client: Client, action: str, still_signed_in: bool):
    make_site()
    client.force_login(member())
    url = f"/identity/o/logout?client_id=community&post_logout_redirect_uri={LOGOUT}"
    client.get(url)
    csrf_client = client
    csrf_client.get("/_allauth/browser/v1/config")
    token = csrf_client.cookies["csrftoken"].value
    response = csrf_client.post(
        "/identity/o/logout",
        {
            "client_id": "community",
            "post_logout_redirect_uri": LOGOUT,
            "action": action,
            "csrfmiddlewaretoken": token,
        },
    )
    assert response.status_code == 302
    assert response["Location"].startswith(LOGOUT)
    signed_in = "_auth_user_id" in client.session
    assert signed_in is still_signed_in
