"""Registers the bot with Telegram (slice 020 research R9). Every deploy runs it through
`setup_site`, so it is idempotent, says nothing secret and never fails the deploy."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand
from django.urls import reverse

from telegram import access, client, texts

# slice 021: who asks to join our groups, and who comes and goes there
ALLOWED_UPDATES = [
    "message",
    "my_chat_member",
    "chat_join_request",
    "chat_member",
    "callback_query",  # slice 022: taps under an event
]


class Command(BaseCommand):
    help = "Register the Telegram bot's webhook and commands (does nothing without a token)."

    def handle(self, *args: Any, **options: Any) -> None:
        if not access.configured():
            self.stdout.write("Telegram: no TELEGRAM_BOT_TOKEN, so it stays off.")
            return
        try:
            username = str((client.call("getMe") or {}).get("username") or "")
            if username.lower() != settings.TELEGRAM_BOT_USERNAME.lower():
                self._warn(
                    f"the token belongs to @{username}, not @{settings.TELEGRAM_BOT_USERNAME}. "
                    "Nothing was registered."
                )
                return
            client.call(
                "setWebhook",
                url=f"{settings.SITE_URL}{reverse('telegram-webhook')}",
                secret_token=access.webhook_secret(),
                allowed_updates=ALLOWED_UPDATES,
            )
            client.call("setMyCommands", commands=texts.commands("en"))
            client.call("setMyCommands", commands=texts.commands("hi"), language_code="hi")
        except client.TelegramError as error:
            self._warn(
                f"{error}. Settings → Telegram shows the state; the next deploy tries again."
            )
            return
        self.stdout.write(self.style.SUCCESS(f"Telegram: @{username} is registered."))

    def _warn(self, message: str) -> None:
        self.stdout.write(self.style.WARNING(f"Telegram: {message}"))
