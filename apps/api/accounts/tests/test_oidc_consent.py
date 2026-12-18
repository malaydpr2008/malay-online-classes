"""Slice 026g: an account made during another site's sign-in records that site (T025)."""

from __future__ import annotations

import pytest
from django.test import Client

from accounts.models import ConsentRecord

from .conftest import BROWSER
from .oidc_helpers import authorize_url, make_site

pytestmark = pytest.mark.django_db


def _signup(client: Client, email: str) -> None:
    response = client.post(
        f"{BROWSER}/auth/signup",
        {"email": email, "full_name": "Ravi", "accept_terms": True},
        content_type="application/json",
    )
    assert response.status_code == 401, response.content


def test_sign_up_during_a_site_sign_in_names_the_site(client: Client):
    make_site()
    client.get(authorize_url())
    _signup(client, "new@x.com")
    record = ConsentRecord.objects.get(user__email="new@x.com")
    assert record.via_site == "community"
    assert "oidc_site" not in client.session  # used once


def test_sign_up_on_the_main_site_names_no_site(client: Client):
    _signup(client, "plain@x.com")
    assert ConsentRecord.objects.get(user__email="plain@x.com").via_site == ""
