"""Settings → Telegram in the workspace (slice 020 US3): Super Admin and Admin only."""

from __future__ import annotations

from typing import Any

from django.urls import include, path, reverse
from wagtail import hooks
from wagtail.admin.menu import MenuItem

from workspace.wagtail_hooks import PermissionMenuItem

from .models import MANAGE_TELEGRAM


@hooks.register("register_admin_urls")
def telegram_urls() -> list[Any]:
    from . import admin_views

    patterns = [path("", admin_views.TelegramSettingsView.as_view(), name="settings")]
    return [path("telegram/", include((patterns, "telegram"), namespace="telegram"))]


@hooks.register("register_settings_menu_item")
def telegram_menu_item() -> MenuItem:
    return PermissionMenuItem(
        "Telegram",
        reverse("telegram:settings"),
        MANAGE_TELEGRAM,
        name="telegram",
        icon_name="mail",
        order=550,
    )
