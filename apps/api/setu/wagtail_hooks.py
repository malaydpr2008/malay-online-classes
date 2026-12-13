"""The institute service (formerly Vidya Setu) in the staff area: one menu item, its pages, and what
waits for the owner."""

from __future__ import annotations

from typing import Any

from django.urls import include, path, reverse
from wagtail import hooks
from wagtail.admin.menu import MenuItem

from workspace import attention
from workspace.wagtail_hooks import PermissionMenuItem

from . import workspace_views as views
from .models import RUN_SETU, PublicPage


def allowed(user: Any) -> bool:
    return bool(user.is_active and user.has_perm(RUN_SETU))


@hooks.register("register_admin_urls")
def setu_urls() -> list[Any]:
    patterns = [
        path("", views.InstitutesPage.as_view(), name="institutes"),
        path("<int:pk>/", views.InstitutePage.as_view(), name="institute"),
        path("<int:pk>/paper/", views.PaperView.as_view(), name="paper"),
        path(
            "<int:pk>/pictures/<int:picture>/", views.PagePictureView.as_view(), name="page_picture"
        ),
    ]
    return [path("setu/", include((patterns, "setu"), namespace="setu"))]


class SetuMenuItem(PermissionMenuItem):
    def render_component(self, request: Any) -> Any:
        component = super().render_component(request)
        count = attention.count(request, "setu-waiting") + attention.count(request, "setu-pages")
        if count:
            component.label = f"{component.label} ({count})"
        return component


@hooks.register("register_admin_menu_item")
def setu_menu_item() -> MenuItem:
    return SetuMenuItem(
        "Shreeji Tutorials",
        reverse("setu:institutes"),
        RUN_SETU,
        name="vidya-setu",
        icon_name="home",
        order=298,
    )


attention.register(
    key="setu-waiting",
    label="Institutes that applied",
    icon="home",
    order=64,
    count=lambda user: views.waiting().count(),
    allowed=allowed,
    url=lambda: reverse("setu:institutes"),
)
attention.register(
    key="setu-pages",
    label="Pages of institutes to check",
    icon="home",
    order=65,
    count=lambda user: PublicPage.objects.waiting().count(),
    allowed=allowed,
    url=lambda: reverse("setu:institutes"),
)
attention.register(
    key="setu-headless",
    label="Institutes without a head",
    icon="home",
    order=66,
    count=lambda user: len(views.without_head()),
    allowed=allowed,
    url=lambda: reverse("setu:institutes"),
)
