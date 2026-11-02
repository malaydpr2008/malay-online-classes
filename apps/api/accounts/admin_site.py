"""Admin site that enforces the staff policy (active staff + TOTP + MFA this session) everywhere."""

from __future__ import annotations

from typing import Any

from django.contrib import admin
from django.contrib.admin.apps import AdminConfig
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect

from .policy import staff_admin_allowed


class SecureAdminSite(admin.AdminSite):
    site_header = "Malay Online Classes — Admin"
    site_title = "MOC Admin"
    index_title = "Administration"

    def has_permission(self, request: HttpRequest) -> bool:
        return staff_admin_allowed(request).allowed

    def admin_view(self, view: Any, cacheable: bool = False) -> Any:
        wrapped = super().admin_view(view, cacheable)

        def guarded(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
            decision = staff_admin_allowed(request)
            if decision.forbidden:
                raise PermissionDenied("Staff access only.")
            if not decision.allowed and decision.redirect_to:
                return HttpResponseRedirect(decision.redirect_to)
            return wrapped(request, *args, **kwargs)

        guarded.admin_site = self  # type: ignore[attr-defined]
        return guarded

    def login(self, request: HttpRequest, extra_context: dict | None = None) -> HttpResponse:
        # One sign-in UI for everyone: the web app's /auth/login (with 2FA step).
        decision = staff_admin_allowed(request)
        if decision.allowed:
            return HttpResponseRedirect(request.GET.get("next") or "/admin/")
        if decision.forbidden:
            raise PermissionDenied("Staff access only.")
        return HttpResponseRedirect(decision.redirect_to or "/auth/login?next=/admin/")


class SecureAdminConfig(AdminConfig):
    default_site = "accounts.admin_site.SecureAdminSite"
