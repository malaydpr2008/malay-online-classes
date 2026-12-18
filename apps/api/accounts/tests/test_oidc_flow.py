"""Slice 026g: the provider answers, and the code flow works (T017, T028; US1, SC-002)."""

from __future__ import annotations

from urllib.parse import parse_qs, urlsplit

import pytest
from django.test import Client, override_settings

from .oidc_helpers import (
    REDIRECT,
    authorize_url,
    code_for,
    exchange,
    id_claims,
    make_site,
    member,
    query_of,
    refresh,
    userinfo,
)

pytestmark = pytest.mark.django_db


def test_discovery_names_our_issuer_and_addresses(client: Client, settings):
    data = client.get("/.well-known/openid-configuration").json()
    assert data["issuer"] == settings.SITE_URL.rstrip("/")
    assert data["authorization_endpoint"].endswith("/identity/o/authorize")
    assert data["token_endpoint"].endswith("/identity/o/api/token")
    assert data["userinfo_endpoint"].endswith("/identity/o/api/userinfo")
    assert data["end_session_endpoint"].endswith("/identity/o/logout")


def test_jwks_publishes_the_signing_key(client: Client):
    keys = client.get("/.well-known/jwks.json").json()["keys"]
    assert len(keys) == 1
    assert keys[0]["kty"] == "RSA"
    assert "d" not in keys[0]  # never the private part


def test_signed_in_member_gets_a_code_and_tokens_at_once(client: Client, settings):
    make_site()
    user = member()
    client.force_login(user)
    code = code_for(client)
    tokens = exchange(Client(), code)
    assert tokens.status_code == 200, tokens.content
    body = tokens.json()
    claims = id_claims(client, body["id_token"])
    assert claims["sub"] == str(user.pk)
    assert claims["iss"] == settings.SITE_URL.rstrip("/")
    assert claims["nonce"] == "n-1"
    info = userinfo(Client(), body["access_token"])
    assert info.status_code == 200
    assert info.json()["sub"] == str(user.pk)


def test_a_site_can_check_the_member_is_still_allowed_in(client: Client):
    """Community spec 007: the refresh grant works while the account is active, and is
    refused once it is blocked; the refresh token changes each time."""
    make_site()
    user = member()
    client.force_login(user)
    first = exchange(Client(), code_for(client)).json()["refresh_token"]
    again = refresh(Client(), first)
    assert again.status_code == 200, again.content
    second = again.json()["refresh_token"]
    assert second != first
    user.is_active = False
    user.save(update_fields=["is_active"])
    blocked = refresh(Client(), second)
    assert blocked.status_code in (400, 401)
    assert blocked.json()["error"] == "invalid_grant"


def test_a_code_works_once(client: Client):
    make_site()
    client.force_login(member())
    code = code_for(client)
    assert exchange(Client(), code).status_code == 200
    assert exchange(Client(), code).status_code == 400


def test_visitor_goes_to_the_plain_sign_in_with_the_way_back(client: Client):
    make_site()
    response = client.get(authorize_url())
    assert response.status_code == 302
    target = urlsplit(response["Location"])
    assert target.path == "/auth/login"
    back = parse_qs(target.query)["next"][0]
    assert back.startswith("/identity/o/authorize?")
    assert query_of(back)["client_id"] == "community"
    assert client.session["oidc_site"] == "community"


def test_visitor_language_follows_ui_locales(client: Client):
    make_site()
    response = client.get(authorize_url(ui_locales="hi"))
    assert urlsplit(response["Location"]).path == "/hi/auth/login"


def test_google_hint_goes_straight_to_the_hand_off_without_the_hint(client: Client):
    make_site()
    response = client.get(authorize_url(provider="google", ui_locales="hi"))
    target = urlsplit(response["Location"])
    assert target.path == "/hi/auth/site/google"
    params = parse_qs(target.query)
    assert params["provider"] == ["google"]
    assert "provider" not in query_of(params["next"][0])


@override_settings(ENABLE_DUMMY_SOCIAL=False, OIDC_TEST_SITE=False)
def test_an_unknown_hint_is_ignored(client: Client):
    make_site()
    response = client.get(authorize_url(provider="dummy"))
    assert urlsplit(response["Location"]).path == "/auth/login"


def test_signed_in_member_with_the_hint_comes_straight_back(client: Client):
    make_site()
    client.force_login(member())
    response = client.get(authorize_url(provider="google"))
    assert response["Location"].startswith(REDIRECT)
    assert "code" in query_of(response["Location"])


def test_prompt_login_does_not_break_headless_only(client: Client):
    make_site()
    response = client.get(authorize_url(prompt="login"))
    assert response.status_code == 302
    target = urlsplit(response["Location"])
    assert target.path == "/auth/login"
    assert "prompt" not in query_of(parse_qs(target.query)["next"][0])


def test_prompt_none_signed_out_answers_login_required(client: Client):
    make_site()
    response = client.get(authorize_url(prompt="none"))
    assert response.status_code == 302
    params = query_of(response["Location"])
    assert response["Location"].startswith(REDIRECT)
    assert params["error"] == "login_required"


def test_the_site_key_is_cleared_once_the_site_gets_its_code(client: Client):
    make_site()
    client.get(authorize_url())
    assert client.session.get("oidc_site") == "community"
    client.force_login(member())
    code_for(client)
    assert "oidc_site" not in client.session
