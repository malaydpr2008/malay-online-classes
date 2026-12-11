"""Sending and tidying (contracts/bot.md § Sending). Logs never hold a chat id, name or text."""

from __future__ import annotations

import contextlib
import logging
from datetime import timedelta
from typing import Any

from celery import shared_task
from django.utils import timezone

from . import client
from .models import (
    Chat,
    Event,
    HandledUpdate,
    JoinRequest,
    LinkCode,
    MemberDelivery,
    Post,
    TelegramAccount,
)

logger = logging.getLogger(__name__)

RETRY_DELAYS = (5, 20, 60)  # after a network failure or a 5xx
MAX_WAITS = 5  # times Telegram may ask us to slow down
KEEP_UPDATES = timedelta(days=7)
KEEP_REQUESTS = timedelta(days=90)
KEEP_MESSAGES = timedelta(days=90)


@shared_task(bind=True, name="telegram.send", max_retries=None, ignore_result=True)
def send(
    self: Any,
    *,
    chat_id: int,
    text: str,
    markup: dict[str, Any] | None = None,
    account_id: int | None = None,
    failures: int = 0,
    waits: int = 0,
) -> None:
    """Sends one message. With `account_id` it is one we started, so the member's choice is read
    again now: they may have stopped, blocked us or left since it was queued."""
    if account_id is not None:
        account = (
            TelegramAccount.objects.select_related("user")
            .filter(pk=account_id, tg_user_id=chat_id)
            .first()
        )
        if account is None or not account.can_message:
            return
    params: dict[str, Any] = {"chat_id": chat_id, "text": text}
    if markup is not None:
        params["reply_markup"] = markup
    again = {"chat_id": chat_id, "text": text, "markup": markup, "account_id": account_id}
    try:
        client.call("sendMessage", **params)
    except client.Blocked:
        TelegramAccount.objects.filter(tg_user_id=chat_id, blocked_at=None).update(
            blocked_at=timezone.now()
        )
    except client.RetryAfter as error:
        if waits >= MAX_WAITS:
            logger.error("telegram gave up: %s", error)
            return
        raise self.retry(
            kwargs={**again, "failures": failures, "waits": waits + 1}, countdown=error.seconds
        ) from None
    except client.Outage as error:
        if failures >= len(RETRY_DELAYS):
            logger.error("telegram gave up after %d tries: %s", failures + 1, error)
            return
        raise self.retry(
            kwargs={**again, "failures": failures + 1, "waits": waits},
            countdown=RETRY_DELAYS[failures],
        ) from None
    except client.Refused as error:
        logger.error("telegram refused a message: %s", error)


@shared_task(name="telegram.purge", ignore_result=True)
def purge() -> int:
    now = timezone.now()
    codes, _ = LinkCode.objects.filter(expires_at__lte=now).delete()
    updates, _ = HandledUpdate.objects.filter(created_at__lte=now - KEEP_UPDATES).delete()
    requests, _ = JoinRequest.objects.filter(decided_at__lte=now - KEEP_REQUESTS).delete()
    # slice 022: who got which message, and who answered what; the totals stay
    from . import answers

    messages, _ = MemberDelivery.objects.filter(post__sent_at__lte=now - KEEP_MESSAGES).delete()
    return codes + updates + requests + messages + answers.purge(now)


# ── Slice 021: our chats ─────────────────────────────────────────────────────────────────────


def _again(task: Any, error: client.TelegramError) -> bool:
    """Queues another try after a wait; False when that wouldn't help or we tried enough."""
    tried = task.request.retries
    if tried >= len(RETRY_DELAYS):
        return False
    if isinstance(error, client.RetryAfter):
        task.retry(countdown=error.seconds, throw=False)
    elif isinstance(error, client.Outage):
        task.retry(countdown=RETRY_DELAYS[tried], throw=False)
    else:
        return False
    return True


@shared_task(bind=True, name="telegram.leave_chat", ignore_result=True)
def leave_chat(self: Any, tg_chat_id: int) -> None:
    """Out of a group that nobody on our staff added the bot to (research R1)."""
    if Chat.objects.in_use().filter(tg_chat_id=tg_chat_id).exists():
        return
    try:
        client.call("leaveChat", chat_id=tg_chat_id)
    except client.TelegramError as error:
        if not _again(self, error):
            logger.warning("telegram: couldn't leave a chat: %s", error)


@shared_task(name="telegram.refresh_chat", ignore_result=True)
def refresh_chat(chat_pk: int) -> None:
    from . import chats

    chat = Chat.objects.in_use().filter(pk=chat_pk).first()
    if chat is not None:
        chats.refresh(chat)


@shared_task(name="telegram.check_chats", ignore_result=True)
def check_chats() -> None:
    """Daily: whatever Telegram's notices missed (FR-005)."""
    for pk in Chat.objects.in_use().values_list("pk", flat=True):
        refresh_chat(pk)


@shared_task(bind=True, name="telegram.turn_away", ignore_result=True)
def turn_away(
    self: Any, *, tg_chat_id: int, tg_user_id: int, private_chat_id: int, text: str
) -> None:
    """Tells a stranger where to register, then declines the request (FR-010)."""
    if text and self.request.retries == 0:
        with contextlib.suppress(client.TelegramError):  # the decision matters more
            client.call("sendMessage", chat_id=private_chat_id, text=text)
    try:
        client.call("declineChatJoinRequest", chat_id=tg_chat_id, user_id=tg_user_id)
    except client.TelegramError as error:
        if not _again(self, error):
            logger.warning("telegram: couldn't decline a join request: %s", error)


@shared_task(bind=True, name="telegram.let_in", ignore_result=True)
def let_in(self: Any, request_pk: int) -> None:
    """Approves a member the chat is for. If Telegram can't be reached, staff find them waiting."""
    from . import joining
    from .messages import greet

    row = JoinRequest.objects.select_related("chat", "user").filter(pk=request_pk).first()
    if row is None or row.state != JoinRequest.State.WAITING:
        return
    try:
        joining.decide(row, approve=True)
    except client.TelegramError as error:
        if not _again(self, error):
            logger.warning("telegram: couldn't approve a join request: %s", error)
        return
    if row.state == JoinRequest.State.APPROVED:
        greet(row)


# ── Slice 021: posts ─────────────────────────────────────────────────────────────────────────


@shared_task(name="telegram.deliver", ignore_result=True)
def deliver(post_pk: int) -> None:
    """Sends a post to the chats still waiting for it; comes back when some have to wait."""
    from . import delivery

    wait = delivery.run(post_pk)
    if wait is not None:
        deliver.apply_async((post_pk,), countdown=wait)


@shared_task(name="telegram.message_members", ignore_result=True)
def message_members(post_pk: int) -> None:
    """About ten seconds of a message to members, then the next ten (022 research R2)."""
    from . import member_delivery

    wait = member_delivery.run(post_pk)
    if wait is not None:
        message_members.apply_async((post_pk,), countdown=wait)


@shared_task(name="telegram.change_post", ignore_result=True)
def change_post(post_pk: int, action: str, after: int = 0) -> None:
    from . import delivery, member_delivery

    if not Post.objects.filter(pk=post_pk, to=Post.To.MEMBERS).exists():
        delivery.change(post_pk, action)
        return
    last = member_delivery.change(post_pk, action, after)
    if last is not None:
        change_post.delay(post_pk, action, last)


@shared_task(name="telegram.post_to_me", ignore_result=True)
def post_to_me(post_pk: int, account_pk: int) -> None:
    """The author's own look at a post before anybody gets it (FR-015); at a message to members
    and an automatic post in both languages."""
    post = Post.objects.filter(pk=post_pk).first()
    if post is not None:
        _show(post, account_pk, ["en", "hi"] if post.body_hi else ["en"])


def _show(post: Post, account_pk: int, languages: list[str]) -> None:
    from . import delivery

    account = TelegramAccount.objects.select_related("user").filter(pk=account_pk).first()
    if account is None or not account.can_message:
        return
    try:
        for language in languages:
            delivery.put(delivery.build(post, language), account.tg_user_id)
    except (client.TelegramError, delivery.Incomplete) as error:
        logger.warning("telegram: a post couldn't be shown to its author: %s", error)


@shared_task(name="telegram.event_to_me", ignore_result=True)
def event_to_me(event_pk: int, account_pk: int) -> None:
    """The author's own look at an event's announcement (022 FR-003)."""
    from . import events

    event = Event.objects.filter(pk=event_pk).first()
    if event is not None:
        _show(events.announcement_of(event), account_pk, ["en"])


@shared_task(name="telegram.refresh_numbers", ignore_result=True)
def refresh_numbers(event_pk: int) -> None:
    """What is on an event's buttons follows the answers (022 research R6)."""
    from . import answers

    wait = answers.refresh(event_pk)
    if wait is not None:
        refresh_numbers.apply_async((event_pk,), countdown=wait)


@shared_task(name="telegram.due", ignore_result=True)
def due() -> None:
    """Every minute: events' announcements and reminders, scheduled posts whose time has come, and
    what a stopped worker left."""
    from . import events, posts

    events.due()
    posts.start_due()
    posts.pick_up()


@shared_task(name="telegram.notice_new", ignore_result=True)
def notice_new() -> None:
    """Every minute: posts about what is new on the website (slice 023)."""
    from . import auto

    auto.notice()
