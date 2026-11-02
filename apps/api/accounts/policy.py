"""Staff admin-access policy (specs/001-accounts-auth/contracts/roles.md).

Used by SecureAdminSite now and by the Wagtail admin hook in slice 002, so every admin area
enforces the same rule: active staff, TOTP enrolled, and MFA used in *this* session.
"""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlencode

from django.http import HttpRequest

# allauth models are imported lazily: this module is loaded while apps are still registering
# (accounts.admin_site.SecureAdminConfig is in INSTALLED_APPS).


@dataclass(frozen=True)
class AdminDecision:
    allowed: bool
    redirect_to: str | None = None  # where to send the user instead (302)
    forbidden: bool = False  # signed in but not staff (403)


def session_used_mfa(request: HttpRequest) -> bool:
    from allauth.account.authentication import get_authentication_records

    # records are tied to the user they were made for (allauth checks the stored user id)
    records = get_authentication_records(request, request.user)
    return any(record.get("method") == "mfa" for record in records)


def _with_next(path: str, next_url: str, **extra: str) -> str:
    return f"{path}?{urlencode({**extra, 'next': next_url})}"


def staff_admin_allowed(request: HttpRequest) -> AdminDecision:
    from allauth.mfa.models import Authenticator
    from allauth.mfa.utils import is_mfa_enabled

    user = request.user
    next_url = request.get_full_path()
    if not user.is_authenticated:
        return AdminDecision(False, _with_next("/auth/login", next_url))
    if not (user.is_active and user.is_staff):
        return AdminDecision(False, forbidden=True)
    if not is_mfa_enabled(user, [Authenticator.Type.TOTP]):
        return AdminDecision(False, _with_next("/me/security", next_url, setup="2fa"))
    if not session_used_mfa(request):
        return AdminDecision(False, _with_next("/auth/login", next_url, reauth="mfa"))
    return AdminDecision(True)
