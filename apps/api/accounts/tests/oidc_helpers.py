"""Helpers for the shared sign-in tests (slice 026g): a registered site and the code flow."""

from __future__ import annotations

import base64
from typing import Any
from urllib.parse import parse_qs, urlencode, urlsplit

import jwt
from allauth.account.models import EmailAddress
from allauth.idp.oidc.models import Client as Site
from django.contrib.auth import get_user_model
from django.test import Client

from accounts.oidc.sites import SCOPES

User = get_user_model()
SECRET = "s" * 40
REDIRECT = "https://community.example/api/v1/auth/oidc/callback/"
LOGOUT = "https://community.example/"


def make_site(site_id: str = "community", *, outside: bool = False, secret: str = SECRET) -> Site:
    site = Site(id=site_id, name=site_id.title())
    site.type = Site.Type.CONFIDENTIAL
    site.skip_consent = not outside
    site.set_scopes(SCOPES)
    site.set_grant_types([Site.GrantType.AUTHORIZATION_CODE, Site.GrantType.REFRESH_TOKEN])
    site.set_response_types(["code"])
    site.set_redirect_uris([REDIRECT])
    site.set_post_logout_redirect_uris([LOGOUT])
    site.set_secret(secret)
    site.save()
    return site


def member(email: str = "asha@x.com", *, verified: bool = True, **fields: Any) -> Any:
    user = User.objects.create_user(email=email, password="Strong-pass-2026", **fields)
    EmailAddress.objects.create(user=user, email=email, primary=True, verified=verified)
    return user


def authorize_url(site_id: str = "community", redirect: str = REDIRECT, **extra: str) -> str:
    query = {
        "client_id": site_id,
        "redirect_uri": redirect,
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "state": "st-1",
        "nonce": "n-1",
        **extra,
    }
    return f"/identity/o/authorize?{urlencode(query)}"


def query_of(location: str) -> dict[str, str]:
    return {k: v[0] for k, v in parse_qs(urlsplit(location).query).items()}


def code_for(client: Client, **extra: str) -> str:
    response = client.get(authorize_url(**extra))
    assert response.status_code == 302, response.content[:300]
    location = response["Location"]
    assert location.startswith(REDIRECT), location
    params = query_of(location)
    assert params.get("state") == "st-1"
    return params["code"]


def basic(site_id: str = "community", secret: str = SECRET) -> str:
    return "Basic " + base64.b64encode(f"{site_id}:{secret}".encode()).decode()


def exchange(client: Client, code: str, *, site_id: str = "community", secret: str = SECRET) -> Any:
    return client.post(
        "/identity/o/api/token",
        {"grant_type": "authorization_code", "code": code, "redirect_uri": REDIRECT},
        HTTP_AUTHORIZATION=basic(site_id, secret),
    )


def id_claims(client: Client, id_token: str, site_id: str = "community") -> dict[str, Any]:
    keys = client.get("/.well-known/jwks.json").json()["keys"]
    kid = jwt.get_unverified_header(id_token).get("kid")
    key = next(k for k in keys if k.get("kid") == kid)
    return jwt.decode(
        id_token,
        key=jwt.PyJWK(key).key,
        algorithms=["RS256"],
        audience=site_id,
        options={"verify_iss": False},
    )


def userinfo(client: Client, access_token: str) -> Any:
    return client.get("/identity/o/api/userinfo", HTTP_AUTHORIZATION=f"Bearer {access_token}")


def refresh(client: Client, refresh_token: str) -> Any:
    return client.post(
        "/identity/o/api/token",
        {"grant_type": "refresh_token", "refresh_token": refresh_token},
        HTTP_AUTHORIZATION=basic(),
    )
