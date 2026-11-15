"""Admin wiring for the YouTube sync: history actions, menu item, routes, lesson panel (R15)."""

from __future__ import annotations

from typing import Any

from wagtail import hooks
from wagtail.admin.menu import MenuItem

from workspace import attention


@hooks.register("register_log_actions")
def ytsync_log_actions(actions: Any) -> None:
    """Every write by the sync is in the page or video history as "YouTube sync" (FR-006)."""
    actions.register_action("ytsync.create", "Created by YouTube sync", "Created by YouTube sync")
    actions.register_action("ytsync.update", "Updated by YouTube sync", "Updated by YouTube sync")
    actions.register_action("ytsync.link", "YouTube playlist linked", "YouTube playlist linked")
    actions.register_action(
        "ytsync.unlink", "YouTube playlist unlinked", "YouTube playlist unlinked"
    )
    actions.register_action("ytsync.keep", "Kept on the website", "Kept on the website")
    actions.register_action("ytsync.bring_back", "Brought back from YouTube",
                            "Brought back from YouTube")  # fmt: skip


@hooks.register("register_admin_urls")
def ytsync_urls() -> list[Any]:
    from django.urls import include, path

    from . import admin_views as views

    patterns = [
        path("", views.IndexView.as_view(), name="index"),
        path("link/", views.LinkView.as_view(), name="link"),
        path("<int:pk>/", views.DetailView.as_view(), name="detail"),
        path("<int:pk>/sync/", views.SyncNowView.as_view(), name="sync"),
        path("<int:pk>/unlink/", views.UnlinkView.as_view(), name="unlink"),
        path("items/<int:pk>/keep/", views.ItemActionView.as_view(action="keep"), name="keep"),
        path("items/<int:pk>/bring-back/", views.ItemActionView.as_view(action="bring_back"),
             name="bring_back"),
    ]  # fmt: skip
    return [path("youtube-sync/", include((patterns, "ytsync"), namespace="ytsync"))]


class SyncMenuItem(MenuItem):
    def is_shown(self, request: Any) -> bool:
        from .admin_views import policy

        return policy.user_has_permission(request.user, "view")


@hooks.register("register_admin_menu_item")
def ytsync_menu_item() -> MenuItem:
    from django.urls import reverse

    return SyncMenuItem("YouTube sync", reverse("ytsync:index"), icon_name="media", order=262)


def _open_problems(user: Any) -> int:
    from .models import SyncProblem

    return SyncProblem.objects.filter(cleared_at__isnull=True).count()


def _may_see_sync(user: Any) -> bool:
    from .admin_views import policy

    return bool(user.is_active and policy.user_has_permission(user, "view"))


def _sync_url() -> str:
    from django.urls import reverse

    return reverse("ytsync:index")


attention.register(
    key="sync",
    label="YouTube sync problems",
    icon="warning",
    order=50,
    count=_open_problems,
    allowed=_may_see_sync,
    url=_sync_url,
)
