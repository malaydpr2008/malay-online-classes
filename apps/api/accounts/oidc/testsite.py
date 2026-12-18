"""A fake requesting site at /accounts/test-site/ for dev and CI only (slice 026g, T015).

It plays the community site: it starts a sign-in, exchanges the code with its secret, checks the
state, nonce and the ID token's signature against the published keys, and shows the claims it got.
It registers itself as the allowed site `devsite` (secret `OIDC_TEST_SITE_SECRET`). Off unless
`OIDC_TEST_SITE`; production refuses that setting.
"""

from __future__ import annotations

import html
import secrets
from typing import Any
from urllib.parse import urlencode

import jwt
import requests
from allauth.account.internal.decorators import login_not_required
from allauth.idp.oidc.models import Client
from django.conf import settings
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseRedirect
from django.views.decorators.http import require_GET

from .sites import SCOPES

CLIENT_ID = "devsite"
SESSION = "testsite"


def _base() -> str:
    return str(settings.SITE_URL).rstrip("/")


def _origin(request: HttpRequest) -> str:
    """The address the browser used; in CI it is not SITE_URL (127.0.0.1:18080 vs localhost)."""
    return request.build_absolute_uri("/").rstrip("/")


def _internal() -> str:
    """The API itself, for the server-to-server calls a real site makes over the internet."""
    return str(getattr(settings, "OIDC_TEST_SITE_INTERNAL", "http://127.0.0.1:8000")).rstrip("/")


def _secret() -> str:
    return str(getattr(settings, "OIDC_TEST_SITE_SECRET", "") or "dev-only-test-site-secret")


def ensure_client(origin: str = "") -> Client:
    client, _ = Client.objects.get_or_create(id=CLIENT_ID, defaults={"name": "Dev site"})
    client.name = "Dev site"
    client.type = Client.Type.CONFIDENTIAL
    client.skip_consent = True
    client.set_scopes(SCOPES)
    client.set_grant_types([Client.GrantType.AUTHORIZATION_CODE])
    client.set_response_types(["code"])
    origins = sorted({_base(), origin or _base()})
    client.set_redirect_uris([f"{o}/accounts/test-site/callback/" for o in origins])
    client.set_post_logout_redirect_uris([f"{o}/accounts/test-site/" for o in origins])
    if not client.check_secret(_secret()):
        client.set_secret(_secret())
    client.save()
    return client


def _enabled() -> None:
    if not getattr(settings, "OIDC_TEST_SITE", False):
        raise Http404


def _page(body: str) -> HttpResponse:
    return HttpResponse(
        "<!doctype html><html><head><meta charset='utf-8'><title>Dev site</title>"
        "<meta name='viewport' content='width=device-width'></head>"
        "<body style='font-family:sans-serif;max-width:40rem;margin:2rem auto'>"
        f"{body}</body></html>"
    )


@login_not_required
@require_GET
def index(request: HttpRequest) -> HttpResponse:
    _enabled()
    ensure_client(_origin(request))
    state = request.session.get(SESSION, {})
    claims: dict[str, Any] = state.get("claims") or {}
    lang = request.GET.get("ui_locales", "")
    links = [f"<a id='sign-in' href='start/?{urlencode({'ui_locales': lang})}'>Sign in</a>"]
    for provider in ("google", "dummy"):
        query = urlencode({"ui_locales": lang, "provider": provider})
        links.append(
            f"<a id='sign-in-{provider}' href='start/?{query}'>Continue with {provider}</a>"
        )
    links.append(
        f"<a id='check' href='start/?{urlencode({'ui_locales': lang, 'prompt': 'none'})}'>Check</a>"
    )
    if claims:
        links.append(
            f"<a id='sign-out' href='sign-out/?{urlencode({'ui_locales': lang})}'>Sign out</a>"
        )
    rows = "".join(
        f"<dt>{html.escape(k)}</dt><dd data-claim='{html.escape(k)}'>{html.escape(str(v))}</dd>"
        for k, v in sorted(claims.items())
    )
    error = html.escape(str(state.get("error", "")))
    return _page(
        "<h1>Dev site</h1>"
        f"<p id='status'>{'signed in' if claims else 'signed out'}</p>"
        f"<p id='error'>{error}</p>"
        f"<dl id='claims'>{rows}</dl><p>{' · '.join(links)}</p>"
    )


@login_not_required
@require_GET
def start(request: HttpRequest) -> HttpResponse:
    _enabled()
    ensure_client(_origin(request))
    state, nonce = secrets.token_urlsafe(16), secrets.token_urlsafe(16)
    request.session[SESSION] = {"state": state, "nonce": nonce}
    query = {
        "client_id": CLIENT_ID,
        "redirect_uri": f"{_origin(request)}/accounts/test-site/callback/",
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "state": state,
        "nonce": nonce,
    }
    for extra in ("ui_locales", "provider", "prompt"):
        if request.GET.get(extra):
            query[extra] = request.GET[extra]
    return HttpResponseRedirect(f"/identity/o/authorize?{urlencode(query)}")


@login_not_required
@require_GET
def sign_out(request: HttpRequest) -> HttpResponse:
    """As a real site does: forget its own sign-in, then ask the provider (which offers "stay")."""
    _enabled()
    state = request.session.pop(SESSION, None) or {}
    query = {
        "client_id": CLIENT_ID,
        "id_token_hint": state.get("id_token", ""),
        "post_logout_redirect_uri": f"{_origin(request)}/accounts/test-site/",
        "ui_locales": request.GET.get("ui_locales", ""),
    }
    return HttpResponseRedirect(f"/identity/o/logout?{urlencode(query)}")


@login_not_required
@require_GET
def callback(request: HttpRequest) -> HttpResponse:
    _enabled()
    saved = request.session.get(SESSION) or {}
    if not saved.get("state") or request.GET.get("state") != saved["state"]:
        return _done(request, {"error": "state does not match"})
    if request.GET.get("error"):
        return _done(request, {"error": request.GET["error"]})
    host = {"Host": request.get_host()}
    token = requests.post(
        f"{_internal()}/identity/o/api/token",
        data={
            "grant_type": "authorization_code",
            "code": request.GET.get("code", ""),
            "redirect_uri": f"{_origin(request)}/accounts/test-site/callback/",
        },
        auth=(CLIENT_ID, _secret()),
        headers=host,
        timeout=10,
    )
    if token.status_code != 200:
        return _done(request, {"error": f"token {token.status_code}"})
    tokens = token.json()
    keys = requests.get(f"{_internal()}/.well-known/jwks.json", headers=host, timeout=10).json()
    header = jwt.get_unverified_header(tokens["id_token"])
    key = next(k for k in keys["keys"] if k.get("kid") == header.get("kid"))
    id_claims = jwt.decode(
        tokens["id_token"],
        key=jwt.PyJWK(key).key,
        algorithms=["RS256"],
        audience=CLIENT_ID,
        issuer=_base(),
    )
    if id_claims.get("nonce") != saved.get("nonce"):
        return _done(request, {"error": "nonce does not match"})
    info = requests.get(
        f"{_internal()}/identity/o/api/userinfo",
        headers={**host, "Authorization": f"Bearer {tokens['access_token']}"},
        timeout=10,
    )
    if info.status_code != 200:
        return _done(request, {"error": f"userinfo {info.status_code}"})
    return _done(request, {"claims": info.json(), "id_token": tokens["id_token"]})


def _done(request: HttpRequest, state: dict[str, Any]) -> HttpResponse:
    request.session[SESSION] = state
    return HttpResponseRedirect("/accounts/test-site/")
