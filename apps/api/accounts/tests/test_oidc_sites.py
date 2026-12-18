"""Slice 026g US3: only registered sites, exact addresses; own sites skip consent (T019, SC-004)."""

from __future__ import annotations

import pytest
from django.test import Client

from .oidc_helpers import (
    REDIRECT,
    authorize_url,
    code_for,
    exchange,
    make_site,
    member,
    query_of,
)

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("signed_in", [False, True])
def test_unknown_site_is_refused_with_no_redirect(client: Client, signed_in: bool):
    make_site()
    if signed_in:
        client.force_login(member())
    response = client.get(authorize_url(site_id="stranger"))
    assert not response.has_header("Location")
    assert response.status_code in (200, 400)
    assert b"<h1>" in response.content


@pytest.mark.parametrize("signed_in", [False, True])
def test_unregistered_return_address_is_refused_with_no_redirect(client: Client, signed_in: bool):
    make_site()
    if signed_in:
        client.force_login(member())
    response = client.get(authorize_url(redirect="https://evil.example/callback/"))
    assert not response.has_header("Location")


def test_a_lookalike_return_address_is_refused(client: Client):
    make_site()
    client.force_login(member())
    response = client.get(authorize_url(redirect=REDIRECT + "x"))
    assert not response.has_header("Location")


def test_signed_out_refusal_is_a_400_page(client: Client):
    make_site()
    response = client.get(authorize_url(site_id="stranger"))
    assert response.status_code == 400
    assert "oidc_site" not in client.session


def test_owner_site_skips_the_consent_screen(client: Client):
    make_site()
    client.force_login(member())
    response = client.get(authorize_url())
    assert response.status_code == 302
    assert "code" in query_of(response["Location"])


def test_outside_site_asks_for_consent_first(client: Client):
    make_site("outside", outside=True)
    client.force_login(member())
    response = client.get(authorize_url(site_id="outside"))
    assert response.status_code == 200
    assert b'value="grant"' in response.content
    assert "Outside" in response.content.decode()


def test_an_old_secret_is_refused_after_a_change(client: Client):
    site = make_site()
    site.set_secret("n" * 40)
    site.save()
    client.force_login(member())
    code = code_for(client)
    assert exchange(Client(), code).status_code in (400, 401)
    code = code_for(client)
    assert exchange(Client(), code, secret="n" * 40).status_code == 200


def test_site_info_names_a_known_site_only(api):
    make_site()
    known = api.get("/api/v1/auth/sites/community/")
    assert known.status_code == 200
    assert known.json() == {
        "id": "community",
        "name": "Community",
        "url": "https://community.example",
    }
    assert api.get("/api/v1/auth/sites/stranger/").status_code == 404
