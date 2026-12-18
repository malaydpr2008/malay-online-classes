"""The authorize step for other sites, and the site's name for the plain screen (slice 026g).

`SharedAuthorizationView` is allauth's own `AuthorizationView` with one change for a visitor who is
not signed in (research R2, R3): the request is checked *first* (an unknown site or return address
gets an error page and no redirect), then the visitor goes to the web's plain screen, or straight on
to Google with `provider=google`. A signed-in member gets allauth's behaviour unchanged.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

from allauth.account.internal.decorators import login_not_required
from allauth.idp.oidc.internal.oauthlib.server import get_server
from allauth.idp.oidc.internal.oauthlib.utils import extract_params, respond_html_error
from allauth.idp.oidc.views import AuthorizationView
from django.core.exceptions import ValidationError
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.utils.decorators import method_decorator
from drf_spectacular.utils import OpenApiResponse, extend_schema
from oauthlib.oauth2.rfc6749 import errors
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import log
from .sites import client_for, site_origin

SESSION_KEY = "oidc_site"
HINT = "provider"
HINTED_PROVIDERS = {"google"}
# The dummy provider stands in for Google wherever it is enabled (dev, CI, tests).
TEST_PROVIDERS = {"dummy"}
LOCALES = ("en", "hi")


def request_locale(request: HttpRequest) -> str:
    """`ui_locales` (OIDC), else the member's language, else the web's language cookie."""
    for word in request.GET.get("ui_locales", "").split():
        code = word.split("-")[0].lower()
        if code in LOCALES:
            return code
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        return getattr(user, "preferred_language", "en") or "en"
    cookie = request.COOKIES.get("NEXT_LOCALE", "")
    return cookie if cookie in LOCALES else "en"


def web_path(locale: str, path: str) -> str:
    return path if locale == "en" else f"/{locale}{path}"


def _without(request: HttpRequest, *names: str) -> str:
    """This request's own address minus some parameters (the next step comes back here)."""
    query = request.GET.copy()
    for name in names:
        query.pop(name, None)
    prompts = [p for p in query.get("prompt", "").split() if p != "login"]
    if prompts:
        query["prompt"] = " ".join(prompts)
    else:
        query.pop("prompt", None)
    encoded = query.urlencode()
    return request.path + (f"?{encoded}" if encoded else "")


def _allowed_hint(value: str) -> str | None:
    from django.conf import settings

    allowed = set(HINTED_PROVIDERS)
    if getattr(settings, "ENABLE_DUMMY_SOCIAL", False) or getattr(
        settings, "OIDC_TEST_SITE", False
    ):
        allowed |= TEST_PROVIDERS
    return value if value in allowed else None


@method_decorator(login_not_required, name="dispatch")
class SharedAuthorizationView(AuthorizationView):
    def get(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        response = super().get(request, *args, **kwargs)
        self._log(request, response)
        return response

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        response = super().post(request, *args, **kwargs)
        self._log(request, response)
        return response

    def _login_required(self, request: HttpRequest) -> HttpResponse | None:
        # allauth sends `prompt=login` to its own login page, which HEADLESS_ONLY doesn't have; a
        # signed-in member simply continues, a visitor goes to the plain screen (research R2).
        if request.user.is_authenticated:
            return None
        if "none" in request.GET.get("prompt", "").split():
            return None
        return self._send_to_sign_in(request)

    def _send_to_sign_in(self, request: HttpRequest) -> HttpResponse:
        client_id = request.GET.get("client_id") or request.POST.get("client_id")
        try:
            get_server().validate_authorization_request(*extract_params(request))
        except (errors.FatalClientError, ValidationError) as error:
            log.outcome(client_id, None, "refused", getattr(error, "error", "invalid"))
            response = respond_html_error(request, error=error)
            response.status_code = 400
            return response
        except errors.OAuth2Error as error:
            log.outcome(client_id, None, "refused", error.error)
            return HttpResponseRedirect(error.in_uri(error.redirect_uri))
        request.session[SESSION_KEY] = client_id
        locale = request_locale(request)
        hint = _allowed_hint(request.GET.get(HINT, ""))
        back = _without(request, HINT)
        if hint:
            target = web_path(locale, "/auth/site/google")
            query = {"next": back, "provider": hint}
        else:
            target = web_path(locale, "/auth/login")  # shown as the plain screen (FR-005)
            query = {"next": back}
        return HttpResponseRedirect(f"{target}?{urlencode(query)}")

    def _log(self, request: HttpRequest, response: HttpResponse) -> None:
        location = response.get("Location", "") if response.status_code in (301, 302) else ""
        user = request.user if request.user.is_authenticated else None
        client_id = request.GET.get("client_id") or getattr(self, "_request_info", {}).get(
            "client_id"
        )
        if location and ("?code=" in location or "&code=" in location):
            log.outcome(client_id, user.pk if user else None, "ok")
            request.session.pop(SESSION_KEY, None)  # a later sign-up here is the main site's
        elif location and "error=" in location and user is not None:
            log.outcome(client_id, user.pk, "refused", _error_word(location))


def _error_word(location: str) -> str:
    from urllib.parse import parse_qs, urlsplit

    return (parse_qs(urlsplit(location).query).get("error") or ["error"])[0]


class SiteInfoSerializer(serializers.Serializer):
    id = serializers.CharField()
    name = serializers.CharField()
    url = serializers.CharField()


class SiteInfoView(APIView):
    """The name of a site that may use the shared sign-in, for the plain screen (FR-005)."""

    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "oidc_site"

    @extend_schema(
        operation_id="auth_site_retrieve",
        responses={200: SiteInfoSerializer, 404: OpenApiResponse(description="Unknown site")},
        tags=["auth"],
    )
    def get(self, request: Request, client_id: str) -> Response:
        client = client_for(client_id)
        if client is None:
            return Response({"detail": "Not found."}, status=404)
        return Response(
            SiteInfoSerializer(
                {"id": client.id, "name": client.name, "url": site_origin(client)}
            ).data
        )
