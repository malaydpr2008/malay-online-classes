"""Plays Telegram in dev and CI (slice 020 and 021 quickstart.md):

telegram_fake start CODE --chat 5001      the person presses Start with a connect link's code
telegram_fake contact +9198… --chat 5001  they share their own phone number
telegram_fake say /stop --chat 5001       they write something
telegram_fake sent --chat 5001            what the bot sent them, or to a group (JSON)
telegram_fake fail 403 --chat 5001        the next call about this chat fails
telegram_fake group "Class 9" --chat -1001 [--channel] [--topics]   what a group is
telegram_fake added --chat -1001 --by 5001   5001 makes the bot an admin of that group
telegram_fake join --chat -1001 --by 5002    5002 asks to join it
telegram_fake tap going --chat -1001 --by 5002   5002 taps Going (maybe, not_going) under the
                                             group's latest event; prints what they read
telegram_fake look                           the minute beat looks for new pages (slice 023)
"""

from __future__ import annotations

import json
import secrets
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from telegram import auto, chats, event_text, fake, updates

RIGHTS = sorted({**chats.GROUP_RIGHTS, **chats.TOPIC_RIGHTS, **chats.CHANNEL_RIGHTS})


def describe(chat: int, title: str, *, channel: bool = False, topics: bool = False) -> None:
    kind = "channel" if channel else "supergroup"
    fake.set_chat(chat, title=title, type=kind, is_forum=topics, rights=RIGHTS)


def added(chat: int, by: int) -> dict[str, Any]:
    """The update Telegram sends when `by` makes the bot an admin."""
    about = fake.chat(chat)
    return {
        "my_chat_member": {
            "chat": {
                "id": chat,
                "type": about.get("type", "supergroup"),
                "title": about.get("title", "Test group"),
                "is_forum": about.get("is_forum", False),
            },
            "from": {"id": by},
            "new_chat_member": {"status": "administrator", **dict.fromkeys(RIGHTS, True)},
        }
    }


def tap(chat: int, by: int, answer: str) -> dict[str, Any]:
    """The update Telegram sends when `by` taps this answer under the chat's latest event."""
    letter = next((key for key, name in event_text.LETTERS.items() if name == answer), "")
    for call in reversed(fake.calls(chat)):
        rows = (call["params"].get("reply_markup") or {}).get("inline_keyboard") or []
        for button in [button for row in rows for button in row]:
            data = str(button.get("callback_data", ""))
            if letter and data.endswith(f":{letter}"):
                sender = {"id": by, "first_name": "Test", "is_bot": False}
                return {"id": "1", "from": sender, "data": data}
    raise CommandError("No event with this button in that chat.")


class Command(BaseCommand):
    help = "Play Telegram without Telegram (dev and CI only)."

    def add_arguments(self, parser: Any) -> None:
        actions = [
            "start",
            "contact",
            "say",
            "sent",
            "fail",
            "group",
            "added",
            "join",
            "tap",
            "look",
        ]
        parser.add_argument("action", choices=actions)
        parser.add_argument("value", nargs="?", default="")
        parser.add_argument("--chat", type=int, default=5001)
        parser.add_argument("--by", type=int, default=5001, help="Who does it, in a group")
        parser.add_argument("--channel", action="store_true")
        parser.add_argument("--topics", action="store_true")

    def handle(self, *args: Any, **options: Any) -> None:
        if not settings.TELEGRAM_FAKE:
            raise CommandError("Only with the fake Telegram (TELEGRAM_FAKE): dev and CI.")
        action, value, chat, by = (options[key] for key in ("action", "value", "chat", "by"))
        if action == "sent":
            self.stdout.write(json.dumps(fake.calls(chat), ensure_ascii=False))
        elif action == "fail":
            fake.fail_next(chat, int(value))
        elif action == "group":
            title = value or "Test group"
            describe(chat, title, channel=options["channel"], topics=options["topics"])
        elif action == "added":
            if not fake.chat(chat):
                describe(chat, "Test group")
            self._receive(added(chat, by))
        elif action == "join":
            sender = {"id": by, "first_name": "Test", "is_bot": False}
            where = {"id": chat, "type": fake.chat(chat).get("type", "supergroup")}
            self._receive(
                {"chat_join_request": {"chat": where, "from": sender, "user_chat_id": by}}
            )
        elif action == "look":
            auto.notice()
        elif action == "tap":
            query = tap(chat, by, value)
            self._receive({"callback_query": query})
        else:
            self._receive({"message": self._message(action, value, chat)})

    def _message(self, action: str, value: str, chat: int) -> dict[str, Any]:
        message: dict[str, Any] = {
            "chat": {"id": chat, "type": "private"},
            "from": {"id": chat, "first_name": "Test", "is_bot": False},
        }
        if action == "contact":
            message["contact"] = {"phone_number": value, "user_id": chat}
        else:
            message["text"] = f"/start {value}" if action == "start" else value
        return message

    def _receive(self, update: dict[str, Any]) -> None:
        answer = updates.receive({"update_id": secrets.randbelow(2**52), **update})
        if answer is not None:
            self.stdout.write(str(answer.get("text", "")))
