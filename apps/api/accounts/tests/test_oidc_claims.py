"""Slice 026g FR-008: a site receives exactly these facts, nothing about courses or roles (T012)."""

from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client

from accounts.oidc.adapter import CLAIM_KEYS

from .oidc_helpers import code_for, exchange, id_claims, make_site, member, userinfo

pytestmark = pytest.mark.django_db

FAKE_JPEG = b"\xff\xd8\xff\xe0" + b"0" * 64


def _claims(client: Client, user) -> tuple[dict, dict]:
    client.force_login(user)
    body = exchange(Client(), code_for(client)).json()
    return id_claims(client, body["id_token"]), userinfo(Client(), body["access_token"]).json()


def test_userinfo_holds_exactly_the_allowed_facts(client: Client, settings):
    make_site()
    user = member(full_name="Asha Verma", preferred_language="hi")
    user.avatar = SimpleUploadedFile("a.jpg", FAKE_JPEG, content_type="image/jpeg")
    user.save()
    _, info = _claims(client, user)
    assert info == {
        "sub": str(user.pk),
        "email": "asha@x.com",
        "email_verified": True,
        "name": "Asha Verma",
        "picture": settings.SITE_URL.rstrip("/") + user.avatar.url,
        "locale": "hi",
    }
    assert set(info) <= CLAIM_KEYS


def test_id_token_carries_no_extra_personal_facts(client: Client):
    make_site()
    user = member(full_name="Asha Verma")
    claims, _ = _claims(client, user)
    personal = set(claims) - {
        "iss",
        "aud",
        "exp",
        "iat",
        "auth_time",
        "nonce",
        "at_hash",
        "sid",
        "jti",
    }
    assert personal <= CLAIM_KEYS
    for word in ("role", "roles", "is_staff", "groups", "phone", "courses"):
        assert word not in claims


def test_staff_flag_never_reaches_a_site(client: Client):
    make_site()
    user = member(is_staff=True)
    _, info = _claims(client, user)
    assert set(info) <= CLAIM_KEYS


def test_unverified_primary_email_is_not_sent(client: Client):
    from allauth.account.models import EmailAddress

    make_site()
    user = member()
    EmailAddress.objects.filter(user=user).update(verified=False)
    _, info = _claims(client, user)
    assert "email" not in info
    assert "email_verified" not in info


def test_no_photo_means_no_picture_claim(client: Client):
    make_site()
    _, info = _claims(client, member())
    assert "picture" not in info
