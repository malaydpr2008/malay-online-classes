"""The answers people tap under an event, and the numbers on its buttons (slice 022 R5, R6).

Of somebody who isn't connected to a website account we keep only a code made from their Telegram
id with our secret key: the same person counts once, and nobody can read back who it was (FR-008).
"""

from __future__ import annotations

import hashlib
import hmac
import re
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.db.models import Count, Q
from django.db.models.functions import Coalesce
from django.utils import timezone

from . import client, delivery, event_text, limits, texts
from .models import Delivery, Event, EventAnswer, HandledUpdate, Post, TelegramAccount
from .models import TelegramSettings as Switch
from .tasks import refresh_numbers

Kind = HandledUpdate.Kind
Outcome = HandledUpdate.Outcome
TAP = re.compile(r"e:(\d{1,18}):([gmn])")
KEEP_VISITORS = timedelta(days=30)
KEEP_MEMBERS = timedelta(days=90)
FIRST_WAIT = 5  # the taps of five seconds go up together
BETWEEN = 10  # and a group sees at most six changes a minute


def code_of(tg_user_id: int) -> str:
    key = settings.SECRET_KEY.encode()
    return hmac.new(key, f"telegram-person:{tg_user_id}".encode(), hashlib.sha256).hexdigest()


@dataclass(frozen=True)
class Tap:
    kind: str
    outcome: str
    text: str = ""  # what the person reads


def tapped(query: dict[str, Any]) -> Tap:
    """`callback_query`: stores the answer. The numbers follow a few seconds later."""
    sender = query.get("from") or {}
    found = TAP.fullmatch(str(query.get("data") or ""))
    if found is None or not sender.get("id") or sender.get("is_bot"):
        return Tap(Kind.IGNORED, Outcome.OK)
    event = Event.objects.filter(pk=int(found[1])).first()
    if event is None or event.status == Event.Status.DELETED:
        return Tap(Kind.ANSWER, Outcome.UNKNOWN_EVENT)
    tg_user_id = int(sender["id"])
    account = (
        TelegramAccount.objects.select_related("user")
        .filter(tg_user_id=tg_user_id, user__is_active=True)
        .first()
    )
    hindi = str(sender.get("language_code") or "").startswith("hi")
    language = account.user.preferred_language if account else "hi" if hindi else "en"
    if event.is_open:
        return Tap(Kind.ANSWER, Outcome.OK, texts.text("answer_preview", language))
    if event.status == Event.Status.CANCELLED:
        return Tap(Kind.ANSWER, Outcome.TOO_LATE, texts.text("answer_cancelled", language))
    if event.has_started:
        return Tap(Kind.ANSWER, Outcome.TOO_LATE, texts.text("answer_started", language))
    answer = event_text.LETTERS[found[2]]
    EventAnswer.objects.update_or_create(
        event=event,
        person=code_of(tg_user_id),
        defaults={
            "answer": answer,
            "changed_at": timezone.now(),
            "user": account.user if account else None,
        },
    )
    queue_refresh(event.pk)
    said = texts.text(f"answer_{answer}", language)
    if account is None and Switch.load().open_to_members:  # else they couldn't connect (D10)
        said = f"{said} {texts.text('answer_register', language)}"
    return Tap(Kind.ANSWER, Outcome.OK, said)


def adopt(account: TelegramAccount) -> None:
    """Somebody who answered before they connected: from now on the answers are theirs."""
    EventAnswer.objects.filter(person=code_of(account.tg_user_id), user=None).update(
        user=account.user
    )


# ── The numbers under the buttons ────────────────────────────────────────────────────────────


def _pending(event_pk: int) -> str:
    return f"telegram:numbers:{event_pk}"


def _last(event_pk: int) -> str:
    return f"telegram:numbers-at:{event_pk}"


def queue_refresh(event_pk: int) -> None:
    """After a few seconds, together with whatever comes until then."""

    def queue() -> None:
        if cache.add(_pending(event_pk), 1, 60):
            since = time.time() - float(cache.get(_last(event_pk)) or 0)
            refresh_numbers.apply_async(
                (event_pk,), countdown=max(FIRST_WAIT, round(BETWEEN - since))
            )

    transaction.on_commit(queue)


def all_there(event: Event) -> bool:
    """Not once visitors' answers are deleted: the totals then stay as they were."""
    return (event.ends_at or event.starts_at) > timezone.now() - KEEP_VISITORS


def recount(event: Event) -> None:
    answers = {name: Count("pk", filter=Q(answer=name)) for name in EventAnswer.Answer.values}
    totals = event.answers.aggregate(**answers)
    for name, total in totals.items():
        setattr(event, name, total)
    event.save(update_fields=list(totals))


def refresh(event_pk: int) -> float | None:
    """Counts the answers and puts the numbers under the announcement and the latest reminder in
    every chat; the seconds until a chat that is full for now has room, or None."""
    cache.delete(_pending(event_pk))  # first: a tap from now on queues the next round
    event = Event.objects.filter(pk=event_pk).first()
    if event is None or event.status == Event.Status.DELETED:
        return None
    if all_there(event):
        recount(event)
    if event.status != Event.Status.ANNOUNCED:
        return None
    posts = event.posts.filter(to=Post.To.CHATS, part__in=event_text.TAPPED).order_by("-pk")
    latest = [post for post in posts if post.part != Post.Part.ANNOUNCEMENT][:1]
    shown = latest + [post for post in posts if post.part == Post.Part.ANNOUNCEMENT]
    rows = Delivery.objects.filter(post__in=shown, status=Delivery.Status.SENT)
    waits = [_put(event, row) for row in rows.select_related("post", "chat")]
    cache.set(_last(event_pk), time.time(), 60)
    return max(waits, default=0.0) or None


def _put(event: Event, row: Delivery) -> float:
    if row.shown == event.numbers or not row.message_ids:
        return 0.0
    if wait := limits.wait_for_group(row.chat.tg_chat_id):
        return wait
    buttons = event_text.keyboard(event, row.post.part)
    try:
        delivery.patiently(
            lambda: client.call(
                "editMessageReplyMarkup",
                chat_id=row.chat.tg_chat_id,
                message_id=row.message_ids[0],
                reply_markup=buttons,
            )
        )
    except client.RetryAfter as error:
        return float(error.seconds)
    except client.TelegramError:
        pass  # the message is gone, or it already says so: the next tap tries again
    Delivery.objects.filter(pk=row.pk).update(shown=event.numbers)
    return 0.0


def purge(now: datetime) -> int:
    """Visitors' answers 30 days after the event, members' 90 days after it (FR-008, FR-021)."""
    old = EventAnswer.objects.alias(over_at=Coalesce("event__ends_at", "event__starts_at"))
    visitors, _ = old.filter(user=None, over_at__lte=now - KEEP_VISITORS).delete()
    members, _ = old.filter(over_at__lte=now - KEEP_MEMBERS).delete()
    return visitors + members
