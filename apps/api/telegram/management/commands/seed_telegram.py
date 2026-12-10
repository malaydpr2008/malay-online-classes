"""Demo groups, posts and events (slice 021 and 022 quickstarts). Development and CI only.
Idempotent.

Three chats (a class group with topics, a group for everyone and a channel), members of
`seed_profiles` in the class group, one waiting request, a draft of a post, of a message to
members and of an event, and a saved text. The chats exist only in the
fake Telegram. `--volume N` adds N chats for timing.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.core.management.base import BaseCommand
from django.utils import timezone

from core.seeding import refuse_in_production
from telegram.models import (
    Chat,
    Event,
    JoinRequest,
    Membership,
    Post,
    SavedText,
    TelegramAccount,
    Topic,
)

from .telegram_fake import RIGHTS, describe

CHATS: list[tuple[int, str, dict[str, Any]]] = [
    (
        -1_009_001,
        "Class 9 · Maths",
        {
            "is_forum": True,
            "audience": {"answers": {"class": ["class-9"]}, "verified": False},
            "join_mode": Chat.JoinMode.APPROVAL,
            "invite_link": "https://t.me/+seed-class-9",
        },
    ),
    (-1_009_002, "Everyone at Malay Online Classes", {}),
    (
        -1_009_003,
        "News channel",
        {
            "kind": Chat.Kind.CHANNEL,
            "join_mode": Chat.JoinMode.OPEN,
            "invite_link": "https://t.me/+seed-news",
        },
    ),
]


class Command(BaseCommand):
    help = "Seed demo Telegram chats and a draft post (development and CI only)"

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument("--volume", type=int, default=0, metavar="N", help="Add N chats")

    def handle(self, *args: Any, **options: Any) -> None:
        refuse_in_production("seed_telegram")
        class_9, everyone, _ = [self._chat(*row) for row in CHATS]
        for number, name in enumerate(("Algebra", "Geometry"), start=2):
            Topic.objects.get_or_create(chat=class_9, thread_id=number, defaults={"name": name})
        people = [
            account.user
            for account in TelegramAccount.objects.select_related("user").order_by("pk")[:5]
        ]
        for user in people[:4]:
            Membership.objects.get_or_create(
                chat=class_9, user=user, defaults={"joined_at": timezone.now()}
            )
        for user in people[4:]:
            JoinRequest.objects.get_or_create(chat=class_9, user=user)
        if not Post.objects.exists():
            Post.objects.create(
                body="<p><b>New lesson today</b></p><p>Linear equations, at 5 pm.</p>",
                targets=[str(class_9.pk), str(everyone.pk)],
            )
            Post.objects.create(
                to=Post.To.MEMBERS,
                body="<p>Your class starts again on Monday.</p>",
                body_hi="<p>आपकी कक्षा सोमवार से फिर शुरू होगी।</p>",
                audience={"answers": {}, "verified": False, "chats": [class_9.pk]},
            )
        if not Event.objects.exists():
            Event.objects.create(
                title="Doubt session: linear equations",
                starts_at=timezone.now() + timedelta(days=3),
                place="Online",
                link="https://example.com/meeting",
                body="<p>Bring your questions.</p>",
                targets=[str(class_9.pk), str(everyone.pk)],
            )
        SavedText.objects.get_or_create(
            name="Holiday",
            defaults={
                "body": "<p>There is no class tomorrow.</p>",
                "body_hi": "<p>कल कक्षा नहीं होगी।</p>",
            },
        )
        for number in range(options["volume"]):
            self._chat(-1_010_000 - number, f"Volume {number}", {})
        self.stdout.write(f"{Chat.objects.count()} chats, {Post.objects.count()} posts")

    def _chat(self, tg_chat_id: int, title: str, fields: dict[str, Any]) -> Chat:
        values = {
            "kind": Chat.Kind.SUPERGROUP,
            "title": title,
            "rights": RIGHTS,
            "member_count": 12,
            "checked_at": timezone.now(),
            **fields,
        }
        chat, _ = Chat.objects.get_or_create(tg_chat_id=tg_chat_id, defaults=values)
        channel = chat.is_channel
        describe(tg_chat_id, title, channel=channel, topics=chat.is_forum)
        return chat
