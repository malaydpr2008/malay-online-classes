"""Overrides of allauth headless views where our rules are stricter than allauth's defaults."""

from __future__ import annotations

from http import HTTPStatus
from typing import Any

from allauth.account.internal.flows.login import record_authentication
from allauth.headless.constants import Client
from allauth.headless.internal.restkit.response import APIResponse
from allauth.headless.mfa.views import ManageTOTPView
from allauth.mfa.adapter import get_adapter
from django.http import HttpRequest, HttpResponse
from django.urls import path


class StaffSafeManageTOTPView(ManageTOTPView):
    """TOTP management with our rules on top of allauth's.

    - Activating: confirming a fresh code proves possession of the authenticator, so the session
      counts as MFA-verified (staff sent to set up 2FA aren't asked for a second code at /admin/).
    - Deleting: headless skips MFAAdapter.can_delete_authenticator; enforce it here.
    """

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        response = super().post(request, *args, **kwargs)
        authenticator = self._get_authenticator() if response.status_code == HTTPStatus.OK else None
        if authenticator:
            record_authentication(request, request.user, "mfa", id=authenticator.pk, type="totp")
        return response

    def delete(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        authenticator = self._get_authenticator()
        if authenticator and not get_adapter().can_delete_authenticator(authenticator):
            error = {
                "code": "cannot_delete_authenticator",
                "message": "Two-step verification is required for staff accounts.",
            }
            return APIResponse(request, errors=[error], status=HTTPStatus.FORBIDDEN)
        return super().delete(request, *args, **kwargs)


# mounted before allauth.headless.urls so these win for both clients
urlpatterns = [
    path(
        f"{client.value}/v1/account/authenticators/totp",
        StaffSafeManageTOTPView.as_api_view(client=client),
    )
    for client in (Client.BROWSER, Client.APP)
]
