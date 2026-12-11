"""What staff can do with a post (slice 021 US1, FR-014 to FR-018), also with one to members
(slice 022 US2). Nothing here talks to Telegram: each action changes the post, then queues the
work."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from django.db import transaction
from django.db.models import Q, QuerySet
from django.utils import timezone

from accounts.models import User

from . import audience, chats, delivery, member_delivery, reasons
from .models import Chat, Delivery, MemberDelivery, Post, TelegramAccount, Topic
from .tasks import change_post, deliver, message_members, post_to_me

Status = Post.Status
STUCK_AFTER = timedelta(minutes=10)
QUIET = timedelta(minutes=1)  # nobody works on a message to members any more
DELETABLE = timedelta(hours=48)  # Telegram's limit in a private chat
A_WEEK = timedelta(days=7)
MANY_A_WEEK = 3  # messages to members; more only warns (022 FR-018)


class NotNow(Exception):
    """The action can't be done; the message says why, in plain words."""


@dataclass(frozen=True)
class Target:
    chat: Chat
    topic: Topic | None = None

    @property
    def key(self) -> str:
        return f"{self.chat.pk}:{self.topic.pk}" if self.topic else str(self.chat.pk)

    @property
    def label(self) -> str:
        return f"{self.chat.title}: {self.topic.name}" if self.topic else self.chat.title


def available_targets() -> list[Target]:
    """Where a post can go now: chats in use where the bot may post, and their open topics."""
    found = []
    for chat in Chat.objects.in_use().prefetch_related("topics"):
        if not chats.can_post(chat):
            continue
        found.append(Target(chat))
        if chat.is_forum:
            found += [Target(chat, topic) for topic in chat.topics.all() if not topic.closed]
    return found


def targets_of(post: Post) -> list[Target]:
    """The chosen chats, those the bot has left since included: they get their own answer."""
    pairs = [str(key).partition(":") for key in post.targets]
    chats_by_pk = Chat.objects.in_bulk([int(chat) for chat, _, _ in pairs])
    topics = Topic.objects.in_bulk([int(topic) for _, _, topic in pairs if topic])
    found = []
    for chat_pk, _, topic_pk in pairs:
        chat = chats_by_pk.get(int(chat_pk))
        topic = topics.get(int(topic_pk)) if topic_pk else None
        if chat is not None and (topic is not None or not topic_pk):
            found.append(Target(chat, topic))
    return found


def _open(post: Post) -> Post:
    found = Post.objects.select_for_update().get(pk=post.pk)
    if not found.is_open:
        raise NotNow("This post was already sent.")
    return found


def _rows(post: Post) -> Any:
    """Its deliveries: to chats, or to members."""
    return post.member_deliveries if post.for_members else post.deliveries


def _check(post: Post) -> None:
    if post.for_members:
        if not audience.receivers(post).exists():
            raise NotNow("Nobody would get it. Press “Change” to choose other people.")
    elif not targets_of(post):
        raise NotNow("Choose at least one chat first.")
    _check_content(post)


def _check_content(post: Post) -> None:
    try:
        delivery.build(post)
    except delivery.Incomplete as error:
        raise NotNow(str(error)) from None


@transaction.atomic
def send(post: Post) -> None:
    post = _open(post)
    _check(post)
    start(post)


def start(post: Post) -> None:
    """Without asking anybody: `send` checked, or the bot decided (`events.py`)."""
    if post.for_members:
        member_delivery.prepare(post)
    else:
        for target in targets_of(post):
            Delivery.objects.get_or_create(post=post, chat=target.chat, topic=target.topic)
    post.status, post.failures_seen_at = Status.SENDING, None
    post.save(update_fields=["status", "failures_seen_at"])
    _queue(post)


def _queue(post: Post) -> None:
    task, post_pk = message_members if post.for_members else deliver, post.pk
    transaction.on_commit(lambda: task.delay(post_pk))


@transaction.atomic
def schedule(post: Post, when: datetime) -> None:
    post = _open(post)
    _check(post)
    if when <= timezone.now():
        raise NotNow("That time has passed. Choose a later one, or send it now.")
    post.status, post.send_at = Status.SCHEDULED, when
    post.save(update_fields=["status", "send_at"])


@transaction.atomic
def unschedule(post: Post) -> None:
    post = _open(post)
    post.status, post.send_at = Status.DRAFT, None
    post.save(update_fields=["status", "send_at"])


def own_account(user: User) -> TelegramAccount:
    account = TelegramAccount.objects.select_related("user").filter(user=user).first()
    if account is None or not account.can_message:
        raise NotNow("Connect your own Telegram first, with updates on and the bot not blocked.")
    return account


def show_me(post: Post, user: User) -> None:
    """Sends the post to the author's own Telegram only (FR-015)."""
    account = own_account(user)
    _check_content(post)
    post_to_me.delay(post.pk, account.pk)


@transaction.atomic
def retry(post: Post, *, unsure: bool = False) -> None:
    """Again for the chats or members where it failed; with `unsure`, for those that never
    answered."""
    post = Post.objects.select_for_update().get(pk=post.pk)
    if post.status not in (Status.PARTLY_FAILED, Status.FAILED):
        raise NotNow("There is nothing to send again.")
    state = Delivery.Status.UNKNOWN if unsure else Delivery.Status.FAILED
    again = (
        _rows(post)
        .filter(status=state)
        .update(status=Delivery.Status.WAITING, error="", tries=0, not_before=None)
    )
    if not again:
        raise NotNow("There is nothing to send again.")
    post.status = Status.SENDING
    post.save(update_fields=["status"])
    _queue(post)


@transaction.atomic
def stop(post: Post) -> None:
    """A message to members goes to nobody further (022 US2)."""
    post = Post.objects.select_for_update().get(pk=post.pk)
    if not post.for_members or post.status != Status.SENDING:
        raise NotNow("It isn't being sent any more.")
    post.status, post.sent_at = Status.STOPPED, timezone.now()
    post.save(update_fields=["status", "sent_at"])
    member_delivery.stop(post)


def can_delete(post: Post) -> bool:
    """From people's private chats Telegram lets a bot delete for 48 hours only."""
    if not post.for_members:
        return post.is_out
    return post.is_out and (post.sent_at or timezone.now()) > timezone.now() - DELETABLE


def seen(post: Post) -> None:
    """Staff read the failures: they leave "Needs your attention"."""
    Post.objects.filter(pk=post.pk).update(failures_seen_at=timezone.now())


def change(post: Post, action: str) -> None:
    """`edit`, `pin`, `unpin` or `delete`, in every chat that has the post."""
    if not post.is_out:
        raise NotNow("This post isn't in any chat.")
    if post.for_members and action in ("pin", "unpin"):
        raise NotNow("A message to members can't be pinned.")
    if action == "delete" and not can_delete(post):
        raise NotNow("Telegram lets the bot delete messages to people for 48 hours only.")
    post_pk = post.pk
    transaction.on_commit(lambda: change_post.delay(post_pk, action))


def stop_following(post: Post) -> None:
    """Staff wrote their own words into an automatic post: they stay (023 FR-006)."""
    Post.objects.filter(pk=post.pk).update(follows=False)


def failed() -> QuerySet[Post]:
    return Post.objects.filter(
        status__in=(Status.PARTLY_FAILED, Status.FAILED), failures_seen_at=None
    )


def this_week() -> int:
    """Messages to members in the last 7 days; what an event sends doesn't count (022 FR-011)."""
    recent = Q(status=Status.SENDING) | Q(sent_at__gte=timezone.now() - A_WEEK)
    return Post.objects.filter(recent, to=Post.To.MEMBERS, event=None).count()


# ── The minute beat ──────────────────────────────────────────────────────────────────────────


def start_due() -> None:
    due = Post.objects.filter(status=Status.SCHEDULED, send_at__lte=timezone.now())
    for post_pk in list(due.values_list("pk", flat=True)):
        with transaction.atomic():
            post = (
                Post.objects.select_for_update(skip_locked=True)
                .filter(pk=post_pk, status=Status.SCHEDULED)
                .first()
            )
            if post is not None:
                start(post)


def pick_up() -> None:
    """A worker stopped in the middle: what it had in hand is unknown, the rest still goes."""
    now = timezone.now()
    Delivery.objects.filter(
        status=Delivery.Status.SENDING, claimed_at__lte=now - STUCK_AFTER
    ).update(status=Delivery.Status.UNKNOWN, error=reasons.NO_ANSWER)
    _pick_up_members(now)
    sending = Post.objects.filter(status=Status.SENDING, to=Post.To.CHATS)
    ready = Delivery.objects.filter(status=Delivery.Status.WAITING).filter(
        Q(not_before=None) | Q(not_before__lte=now)
    )
    for post_pk in sending.filter(pk__in=ready.values("post_id")).values_list("pk", flat=True):
        deliver.delay(post_pk)
    busy = Delivery.objects.filter(
        status__in=(Delivery.Status.WAITING, Delivery.Status.SENDING)
    ).values("post_id")
    for post_pk in list(sending.exclude(pk__in=busy).values_list("pk", flat=True)):
        delivery.finish(post_pk)


def _pick_up_members(now: datetime) -> None:
    waiting, in_hand = MemberDelivery.Status.WAITING, MemberDelivery.Status.SENDING
    MemberDelivery.objects.filter(status=in_hand, claimed_at__lte=now - STUCK_AFTER).update(
        status=MemberDelivery.Status.UNKNOWN, error=reasons.NO_ANSWER_MEMBER
    )
    for post in Post.objects.filter(status=Status.SENDING, to=Post.To.MEMBERS):
        rows = post.member_deliveries
        ready = Q(not_before=None) | Q(not_before__lte=now)
        if rows.filter(ready, status=waiting).exists():
            if not rows.filter(claimed_at__gt=now - QUIET).exists():
                message_members.delay(post.pk)
        elif not rows.filter(status__in=(waiting, in_hand)).exists():
            member_delivery.tally(post.pk)
            delivery.finish(post.pk)
