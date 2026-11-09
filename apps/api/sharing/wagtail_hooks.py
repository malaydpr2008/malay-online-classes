"""The Shares report in the CMS admin's Reports menu (slice 008 US4, research R7)."""

from __future__ import annotations

from typing import Any

from wagtail import hooks
from wagtail.admin.menu import MenuItem

from .reports import PERMISSION


@hooks.register("register_admin_urls")
def sharing_urls() -> list[Any]:
    from django.urls import path

    from .reports import SharesReportView

    return [path("reports/shares/", SharesReportView.as_view(), name="sharing_shares_report")]


class SharesMenuItem(MenuItem):
    def is_shown(self, request: Any) -> bool:
        return bool(request.user.has_perm(PERMISSION))


@hooks.register("register_reports_menu_item")
def shares_menu_item() -> MenuItem:
    from django.urls import reverse

    return SharesMenuItem("Shares", reverse("sharing_shares_report"), icon_name="link", order=900)
