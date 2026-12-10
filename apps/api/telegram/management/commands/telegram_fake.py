"""Plays Telegram in dev and CI (slice 020 quickstart.md):

telegram_fake start CODE --chat 5001      the person presses Start with a connect link's code
telegram_fake contact +9198… --chat 5001  they share their own phone number
telegram_fake say /stop --chat 5001       they write something
telegram_fake sent --chat 5001            what the bot sent them (JSON)
telegram_fake fail 403 --chat 5001        the next call about this chat fails
"""

from __future__ import annotations

import json
import secrets
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from telegram import fake, updates


class Command(BaseCommand):
    help = "Play Telegram without Telegram (dev and CI only)."

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument("action", choices=["start", "contact", "say", "sent", "fail"])
        parser.add_argument("value", nargs="?", default="")
        parser.add_argument("--chat", type=int, default=5001)

    def handle(self, *args: Any, **options: Any) -> None:
        if not settings.TELEGRAM_FAKE:
            raise CommandError("Only with the fake Telegram (TELEGRAM_FAKE): dev and CI.")
        action, value, chat = options["action"], options["value"], options["chat"]
        if action == "sent":
            self.stdout.write(json.dumps(fake.calls(chat), ensure_ascii=False))
            return
        if action == "fail":
            fake.fail_next(chat, int(value))
            return
        message: dict[str, Any] = {
            "chat": {"id": chat, "type": "private"},
            "from": {"id": chat, "first_name": "Test", "is_bot": False},
        }
        if action == "contact":
            message["contact"] = {"phone_number": value, "user_id": chat}
        else:
            message["text"] = f"/start {value}" if action == "start" else value
        updates.receive({"update_id": secrets.randbelow(2**52), "message": message})
