"""Telegram in the workspace: Settings → Telegram (slice 020 US3), and the Telegram menu with Posts,
Chats and Join requests (slice 021), Messages to members, Events and Saved texts (slice 022),
Automatic posts (slice 023).
Super Admin and Admin, each by its own permission."""

from __future__ import annotations

from typing import Any

from django.urls import include, path, reverse
from wagtail import hooks
from wagtail.admin.menu import MenuItem
from wagtail.snippets.models import register_snippet

from workspace import attention, quick_actions
from workspace.wagtail_hooks import PermissionMenuItem

from . import auto, joining, posts
from .event_admin import EventViewSet
from .models import MANAGE_TELEGRAM, RUN_TELEGRAM, Event, Post
from .post_admin import PostViewSet
from .staff import allowed, name_the_save_button, snippet_url, write_url
from .text_admin import SavedTextViewSet

register_snippet(PostViewSet)
register_snippet(EventViewSet)
register_snippet(SavedTextViewSet)
hooks.register("construct_snippet_action_menu", name_the_save_button)


@hooks.register("register_admin_urls")
def telegram_urls() -> list[Any]:
    from . import admin_views, auto_views, event_views, workspace_views

    patterns = [
        path("", admin_views.TelegramSettingsView.as_view(), name="settings"),
        path("automatic/", auto_views.AutomaticPage.as_view(), name="automatic"),
        path("chats/", workspace_views.ChatsPage.as_view(), name="chats"),
        path("chats/<int:pk>/", workspace_views.ChatPage.as_view(), name="chat"),
        path("requests/", workspace_views.RequestsPage.as_view(), name="requests"),
        path("posts/<int:pk>/", workspace_views.PostPage.as_view(), name="post"),
        path("messages/", workspace_views.MessagesPage.as_view(), name="messages"),
        path("events/<int:pk>/", event_views.EventPage.as_view(), name="event"),
    ]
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


# ── Slice 021: the Telegram menu, "Needs your attention" and a quick action ──────────────────


class RunTelegramMenuItem(PermissionMenuItem):
    """Hidden without a bot token too (021 FR-002)."""

    def is_shown(self, request: Any) -> bool:
        return allowed(request.user)


@hooks.register("register_admin_menu_item")
def messages_menu_item() -> MenuItem:
    return RunTelegramMenuItem(
        "Messages to members",
        reverse("telegram:messages"),
        RUN_TELEGRAM,
        name="telegram-messages",
        icon_name="user",
        order=292,
    )


@hooks.register("register_admin_menu_item")
def automatic_menu_item() -> MenuItem:
    return RunTelegramMenuItem(
        "Automatic posts",
        reverse("telegram:automatic"),
        RUN_TELEGRAM,
        name="telegram-automatic",
        icon_name="rotate",
        order=295,
    )


@hooks.register("register_admin_menu_item")
def chats_menu_item() -> MenuItem:
    return RunTelegramMenuItem(
        "Chats",
        reverse("telegram:chats"),
        RUN_TELEGRAM,
        name="telegram-chats",
        icon_name="group",
        order=296,
    )


class RequestsMenuItem(RunTelegramMenuItem):
    def render_component(self, request: Any) -> Any:
        component = super().render_component(request)
        count = attention.count(request, "telegram-requests")
        if count:
            component.label = f"{component.label} ({count})"
        return component


@hooks.register("register_admin_menu_item")
def requests_menu_item() -> MenuItem:
    return RequestsMenuItem(
        "Join requests",
        reverse("telegram:requests"),
        RUN_TELEGRAM,
        name="telegram-requests",
        icon_name="user",
        order=297,
    )


attention.register(
    key="telegram-requests",
    label="Telegram join requests",
    icon="user",
    order=61,
    count=lambda user: joining.waiting().count(),
    allowed=allowed,
    url=lambda: reverse("telegram:requests"),
)
attention.register(
    key="telegram-failed",
    label="Telegram posts that failed",
    icon="mail",
    order=62,
    count=lambda user: posts.failed().count(),
    allowed=allowed,
    url=lambda: f"{snippet_url(Post, 'list')}?status=failed",
)
attention.register(
    key="telegram-auto",
    label="Automatic Telegram posts to check",
    icon="mail",
    order=63,
    count=lambda user: auto.waiting().count(),
    allowed=allowed,
    url=lambda: f"{snippet_url(Post, 'list')}?status=auto",
)
quick_actions.register(
    key="telegram-post",
    label="New Telegram post",
    icon="mail",
    order=60,
    url=lambda request: write_url() if allowed(request.user) else None,
)
quick_actions.register(
    key="telegram-event",
    label="New event",
    icon="date",
    order=61,
    url=lambda request: snippet_url(Event, "add") if allowed(request.user) else None,
)
