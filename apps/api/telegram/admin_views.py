"""Settings → Telegram (slice 020 US3): does the bot work, who sees it, a test message."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, cast

from django.conf import settings
from django.contrib import messages
from django.db.models import F
from django.http import HttpRequest, HttpResponseBase
from django.shortcuts import redirect
from django.urls import reverse

from accounts.models import User
from workspace.views import WorkspacePage

from . import access, client
from .messages import to_member
from .models import MANAGE_TELEGRAM, TelegramAccount, TelegramSettings

STATUS_TIMEOUT = 3


def status() -> dict[str, Any]:
    """Telegram's own view of our webhook; `problem` in plain words when something is wrong."""
    if not access.configured():
        return {"configured": False}
    found: dict[str, Any] = {"configured": True, "receiving": False, "problem": "", "waiting": 0}
    try:
        info = client.call("getWebhookInfo", timeout=STATUS_TIMEOUT) or {}
    except client.Refused:
        found["problem"] = "Telegram refused the bot's token. Check TELEGRAM_BOT_TOKEN."
        return found
    except client.TelegramError:
        found["problem"] = "Telegram can't be reached right now. Try again in a minute."
        return found
    found["waiting"] = int(info.get("pending_update_count") or 0)
    found["receiving"] = info.get("url") == f"{settings.SITE_URL}{reverse('telegram-webhook')}"
    if not found["receiving"]:
        found["problem"] = "The bot isn't registered yet. The next deploy registers it."
    elif info.get("last_error_message"):
        found["last_error"] = str(info["last_error_message"])
        if stamp := info.get("last_error_date"):
            found["last_error_at"] = datetime.fromtimestamp(int(stamp), tz=UTC)
    return found


def counts() -> dict[str, int]:
    connected = TelegramAccount.objects.filter(user__is_active=True)
    return {
        "connected": connected.count(),
        "off": connected.filter(updates_off_at__isnull=False).count(),
        "blocked": connected.filter(blocked_at__isnull=False).count(),
        "verified": User.objects.exclude(phone="").filter(phone=F("verified_phone")).count(),
    }


class TelegramSettingsView(WorkspacePage):
    template_name = "telegram/settings.html"
    permission = MANAGE_TELEGRAM
    header_icon = "mail"
    page_title = "Telegram"
    http_method_names = ["get", "head", "options", "post"]

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context.update(
            status=status(),
            counts=counts(),
            bot=settings.TELEGRAM_BOT_USERNAME,
            open_to_members=TelegramSettings.load().open_to_members,
            connect_url="/me/telegram",
        )
        return context

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        action = request.POST.get("action")
        if action == "switch":
            self._switch(request)
        elif action == "test":
            self._test(request)
        return redirect("telegram:settings")

    def _switch(self, request: HttpRequest) -> None:
        chosen = request.POST.get("open") == "1"
        current = TelegramSettings.load()
        if current.open_to_members != chosen:
            current.open_to_members = chosen
            current.save()
        messages.success(
            request,
            "Telegram is open to all members." if chosen else "Only staff see Telegram now.",
        )

    def _test(self, request: HttpRequest) -> None:
        if to_member(cast(User, request.user), "test"):
            messages.success(request, "Test message sent. Look in Telegram.")
        else:
            messages.warning(
                request,
                "Nothing was sent: connect your own Telegram first, with updates on and the bot "
                "not blocked.",
            )
