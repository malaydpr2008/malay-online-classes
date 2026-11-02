"""`/cms-admin/` access policy (research R10, contracts/permissions.md).

Every admin URL (dashboard, editors, choosers, previews, Wagtail's own login/logout) first passes
the slice-001 staff policy (`accounts.policy.staff_admin_allowed`), then needs Wagtail's
`access_admin`.
User and group editing stays in `/admin/`, which enforces the role rules (FR-004).
"""

from __future__ import annotations

from collections.abc import Callable

from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseRedirect

from accounts.policy import staff_admin_allowed

CMS_ADMIN_PREFIX = "/cms-admin/"
BLOCKED_PREFIXES = (f"{CMS_ADMIN_PREFIX}users/", f"{CMS_ADMIN_PREFIX}groups/")


class CmsAdminPolicyMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if request.path.startswith(CMS_ADMIN_PREFIX):
            decision = staff_admin_allowed(request)
            if decision.forbidden:
                raise PermissionDenied("Staff access only.")
            if not decision.allowed:
                return HttpResponseRedirect(decision.redirect_to or "/auth/login")
            if not request.user.has_perm("wagtailadmin.access_admin"):
                raise PermissionDenied("No access to the content admin.")
            if request.path.startswith(BLOCKED_PREFIXES):
                raise Http404("Manage users and roles in /admin/.")
        return self.get_response(request)
