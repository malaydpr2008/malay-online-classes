"""What staff can do with a post (slice 021 US1, FR-014 to FR-018). Nothing here talks to Telegram:
each action changes the post, then queues the work."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from django.db import transaction
from django.db.models import Q, QuerySet
from django.utils import timezone

from accounts.models import User

from . import chats, delivery, reasons
from .models import Chat, Delivery, Post, TelegramAccount, Topic
from .tasks import change_post, deliver, post_to_me

Status = Post.Status
STUCK_AFTER = timedelta(minutes=10)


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


def _check(post: Post) -> None:
    if not targets_of(post):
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
    _start(post)


def _start(post: Post) -> None:
    for target in targets_of(post):
        Delivery.objects.get_or_create(post=post, chat=target.chat, topic=target.topic)
    post.status, post.failures_seen_at = Status.SENDING, None
    post.save(update_fields=["status", "failures_seen_at"])
    post_pk = post.pk
    transaction.on_commit(lambda: deliver.delay(post_pk))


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


def show_me(post: Post, user: User) -> None:
    """Sends the post to the author's own Telegram only (FR-015)."""
    account = TelegramAccount.objects.select_related("user").filter(user=user).first()
    if account is None or not account.can_message:
        raise NotNow("Connect your own Telegram first, with updates on and the bot not blocked.")
    _check_content(post)
    post_to_me.delay(post.pk, account.pk)


@transaction.atomic
def retry(post: Post, *, unsure: bool = False) -> None:
    """Again for the chats where it failed; with `unsure`, for those that never answered."""
    post = Post.objects.select_for_update().get(pk=post.pk)
    if post.status not in (Status.PARTLY_FAILED, Status.FAILED):
        raise NotNow("There is nothing to send again.")
    state = Delivery.Status.UNKNOWN if unsure else Delivery.Status.FAILED
    again = post.deliveries.filter(status=state).update(
        status=Delivery.Status.WAITING, error="", tries=0, not_before=None
    )
    if not again:
        raise NotNow("There is nothing to send again.")
    post.status = Status.SENDING
    post.save(update_fields=["status"])
    post_pk = post.pk
    transaction.on_commit(lambda: deliver.delay(post_pk))


def seen(post: Post) -> None:
    """Staff read the failures: they leave "Needs your attention"."""
    Post.objects.filter(pk=post.pk).update(failures_seen_at=timezone.now())


def change(post: Post, action: str) -> None:
    """`edit`, `pin`, `unpin` or `delete`, in every chat that has the post."""
    if not post.is_out:
        raise NotNow("This post isn't in any chat.")
    post_pk = post.pk
    transaction.on_commit(lambda: change_post.delay(post_pk, action))


def failed() -> QuerySet[Post]:
    return Post.objects.filter(
        status__in=(Status.PARTLY_FAILED, Status.FAILED), failures_seen_at=None
    )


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
                _start(post)


def pick_up() -> None:
    """A worker stopped in the middle: what it had in hand is unknown, the rest still goes."""
    now = timezone.now()
    Delivery.objects.filter(
        status=Delivery.Status.SENDING, claimed_at__lte=now - STUCK_AFTER
    ).update(status=Delivery.Status.UNKNOWN, error=reasons.NO_ANSWER)
    sending = Post.objects.filter(status=Status.SENDING)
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
