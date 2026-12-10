"""The Telegram link (slice 020, specs/020-telegram-link/data-model.md)."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone
from modelcluster.fields import ParentalKey
from modelcluster.models import ClusterableModel
from wagtail.contrib.settings.models import BaseGenericSetting
from wagtail.fields import RichTextField
from wagtail.models import Orderable

MANAGE_TELEGRAM = "telegram.manage_telegram"
RUN_TELEGRAM = "telegram.run_telegram"  # chats, posts and join requests (slice 021)


class TelegramAccount(models.Model):
    """A member's Telegram, connected by pressing Start with their one-time link."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="telegram"
    )
    # Also the private chat's id. Only the member's own data export ever shows it (FR-026).
    tg_user_id = models.BigIntegerField(unique=True)
    first_name = models.CharField(max_length=128, blank=True)
    username = models.CharField(max_length=64, blank=True)
    linked_at = models.DateTimeField(default=timezone.now)
    updates_off_at = models.DateTimeField(null=True, blank=True)
    blocked_at = models.DateTimeField(null=True, blank=True)
    # A number other than the profile's was shared. The number itself is never kept (FR-010).
    phone_mismatch_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Telegram connection"

    def __str__(self) -> str:
        return f"Telegram connection {self.pk}"

    @property
    def can_message(self) -> bool:
        """May we start a message to this person? (FR-013)"""
        return self.updates_off_at is None and self.blocked_at is None and self.user.is_active


class LinkCode(models.Model):
    """A one-time connect link, kept only as a hash (research R3). Deleted when used."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="telegram_code"
    )
    code_hash = models.CharField(max_length=64, unique=True)
    consent_text_version = models.CharField(max_length=16)
    created_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField()

    class Meta:
        verbose_name = "connect code"

    def __str__(self) -> str:
        return f"connect code {self.pk}"


class HandledUpdate(models.Model):
    """What we did with one Telegram update: no person, no text (FR-018). Kept 7 days."""

    class Kind(models.TextChoices):
        START = "start"
        STOP = "stop"
        CONTACT = "contact"
        DISCONNECT = "disconnect"
        HELP = "help"
        BLOCKED = "blocked"
        UNBLOCKED = "unblocked"
        IGNORED = "ignored"
        # slice 021: our chats
        CHAT = "chat"
        JOIN_REQUEST = "join_request"
        MEMBER = "member"
        TOPIC = "topic"
        GROUPS = "groups"

    class Outcome(models.TextChoices):
        OK = "ok"
        EXPIRED = "expired"
        MISMATCH = "mismatch"
        NOT_OWN_CONTACT = "not_own_contact"
        TAKEN = "taken"
        STRANGER = "stranger"
        ERROR = "error"
        APPROVED = "approved"
        DECLINED = "declined"
        WAITING = "waiting"
        LEFT_CHAT = "left_chat"

    update_id = models.BigIntegerField(unique=True)
    kind = models.CharField(max_length=16, choices=Kind.choices, default=Kind.IGNORED)
    outcome = models.CharField(max_length=16, choices=Outcome.choices, default=Outcome.OK)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        verbose_name = "handled update"

    def __str__(self) -> str:
        return f"{self.update_id}: {self.kind} {self.outcome}"


class TelegramSettings(BaseGenericSetting):
    """Edited only on Settings → Telegram (`admin_views.py`)."""

    open_to_members = models.BooleanField(
        "Open to all members",
        default=False,
        help_text="Off: only staff see “Connect Telegram” on the website.",
    )

    class Meta:
        verbose_name = "Telegram"
        default_permissions = ()
        permissions = [("manage_telegram", "Can manage the Telegram bot")]

    def __str__(self) -> str:
        return "Telegram settings"


# ── Slice 021: chats and posts (specs/021-telegram-workspace/data-model.md) ──────────────────


class ChatQuerySet(models.QuerySet["Chat"]):
    def in_use(self) -> ChatQuerySet:
        return self.filter(removed_at=None)


class Chat(models.Model):
    """A group or channel where staff made the bot an admin."""

    class Kind(models.TextChoices):
        GROUP = "group", "Group"
        SUPERGROUP = "supergroup", "Group"
        CHANNEL = "channel", "Channel"

    class JoinMode(models.TextChoices):
        OFF = "off", "No link"
        APPROVAL = "approval", "The bot approves"
        OPEN = "open", "Anyone with the link"

    tg_chat_id = models.BigIntegerField(unique=True)
    kind = models.CharField(max_length=12, choices=Kind.choices)
    title = models.CharField(max_length=255)
    username = models.CharField(max_length=64, blank=True)
    is_forum = models.BooleanField(default=False)
    rights = models.JSONField(default=list, blank=True)  # the `can_*` names the bot holds
    member_count = models.PositiveIntegerField(null=True, blank=True)
    # {"answers": {question key: [choice keys]}, "verified": bool}; empty = every connected member
    audience = models.JSONField(default=dict, blank=True)
    join_mode = models.CharField(max_length=8, choices=JoinMode.choices, default=JoinMode.OFF)
    invite_link = models.CharField(max_length=255, blank=True)
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    removed_at = models.DateTimeField(null=True, blank=True)
    checked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    objects = ChatQuerySet.as_manager()

    class Meta:
        ordering = ["title", "pk"]
        verbose_name = "Telegram chat"
        default_permissions = ()
        permissions = [("run_telegram", "Can run Telegram chats and posts")]

    def __str__(self) -> str:
        return self.title

    @property
    def is_channel(self) -> bool:
        return self.kind == self.Kind.CHANNEL

    def can(self, right: str) -> bool:
        return right in self.rights


class Topic(models.Model):
    """A forum topic we know of. Telegram has no list of them (research R2)."""

    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name="topics")
    thread_id = models.BigIntegerField()
    name = models.CharField(max_length=128)
    closed = models.BooleanField(default=False)

    class Meta:
        ordering = ["name", "pk"]
        default_permissions = ()
        constraints = [
            models.UniqueConstraint(fields=["chat", "thread_id"], name="telegram_topic_unique")
        ]

    def __str__(self) -> str:
        return self.name


class Membership(models.Model):
    """A connected member in one of our chats. Nobody else in a group is recorded (FR-020)."""

    class State(models.TextChoices):
        IN = "in", "In the chat"
        LEFT = "left", "Left"
        REMOVED = "removed", "Removed by staff"

    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="telegram_memberships"
    )
    state = models.CharField(max_length=8, choices=State.choices, default=State.IN)
    muted_until = models.DateTimeField(null=True, blank=True)
    joined_at = models.DateTimeField(null=True, blank=True)
    changed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-changed_at"]
        default_permissions = ()
        constraints = [
            models.UniqueConstraint(fields=["chat", "user"], name="telegram_membership_unique")
        ]

    def __str__(self) -> str:
        return f"membership {self.pk}"

    @property
    def is_muted(self) -> bool:
        return self.muted_until is not None and self.muted_until > timezone.now()


class JoinRequest(models.Model):
    """A connected member asked to join. Strangers never get a row (FR-010)."""

    class State(models.TextChoices):
        WAITING = "waiting", "Waiting"
        APPROVED = "approved", "Approved"
        DECLINED = "declined", "Declined"
        GONE = "gone", "Taken back"

    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name="join_requests")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="telegram_join_requests"
    )
    state = models.CharField(max_length=8, choices=State.choices, default=State.WAITING)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    created_at = models.DateTimeField(default=timezone.now)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at"]
        default_permissions = ()
        constraints = [
            models.UniqueConstraint(
                fields=["chat", "user"],
                condition=models.Q(state="waiting"),
                name="telegram_one_waiting_request",
            )
        ]

    def __str__(self) -> str:
        return f"join request {self.pk}"


class Post(ClusterableModel):
    """One message for many chats. Saving never sends; `posts.py` does (FR-014)."""

    class Kind(models.TextChoices):
        TEXT = "text", "Text"
        PHOTOS = "photos", "Photos"
        DOCUMENT = "document", "Document"
        POLL = "poll", "Poll"
        QUIZ = "quiz", "Quiz"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SCHEDULED = "scheduled", "Scheduled"
        SENDING = "sending", "Sending"
        SENT = "sent", "Sent"
        PARTLY_FAILED = "partly_failed", "Sent, some failed"
        FAILED = "failed", "Failed"
        DELETED = "deleted", "Deleted everywhere"

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    kind = models.CharField("Type", max_length=8, choices=Kind.choices, default=Kind.TEXT)
    body = RichTextField(
        "Text",
        blank=True,
        features=["bold", "italic", "strikethrough", "link", "ul", "blockquote"],
        help_text="Up to 4,096 characters; up to 1,024 with photos or a document.",
    )
    document = models.ForeignKey(
        "wagtaildocs.Document",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Up to 25 MB, from the library.",
    )
    question = models.CharField(max_length=300, blank=True)
    options = models.TextField(
        "Answers", blank=True, help_text="One answer a line, 2 to 12, up to 100 characters each."
    )
    multiple = models.BooleanField("Allow several answers", default=False)
    correct = models.PositiveSmallIntegerField(
        "Right answer", null=True, blank=True, help_text="Its line number: 1 for the first."
    )
    explanation = models.CharField(
        max_length=200, blank=True, help_text="Shown after someone answers the quiz."
    )
    silent = models.BooleanField("Send without a sound", default=False)
    pin = models.BooleanField("Pin it in each chat", default=False)
    targets = models.JSONField(default=list, blank=True)  # "<chat pk>" or "<chat pk>:<topic pk>"
    send_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=13, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(default=timezone.now)
    sent_at = models.DateTimeField(null=True, blank=True)
    failures_seen_at = models.DateTimeField(null=True, blank=True)
    sent_files = models.JSONField(default=list, blank=True)  # Telegram's `file_id`s, reused

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Telegram post"
        default_permissions = ()

    def __str__(self) -> str:
        return f"Telegram post {self.pk}"  # the audit log's label: never the text

    @property
    def is_open(self) -> bool:
        """Not sent yet: everything can still change."""
        return self.status in (self.Status.DRAFT, self.Status.SCHEDULED)

    @property
    def is_out(self) -> bool:
        return self.status in (self.Status.SENT, self.Status.PARTLY_FAILED)

    @property
    def answers(self) -> list[str]:
        return [line.strip() for line in self.options.splitlines() if line.strip()]


class PostPhoto(Orderable):
    post = ParentalKey(Post, on_delete=models.CASCADE, related_name="photos")
    # null = deleted from the library since: the post then refuses to go
    image = models.ForeignKey(
        "wagtailimages.Image", null=True, on_delete=models.SET_NULL, related_name="+"
    )

    class Meta(Orderable.Meta):
        default_permissions = ()


class PostButton(Orderable):
    post = ParentalKey(Post, on_delete=models.CASCADE, related_name="buttons")
    label = models.CharField(max_length=40)
    url = models.URLField("Link", max_length=500)

    class Meta(Orderable.Meta):
        default_permissions = ()


class Delivery(models.Model):
    """The post in one chat (research R6): the row is claimed, so it goes there once."""

    class Status(models.TextChoices):
        WAITING = "waiting", "Waiting"
        SENDING = "sending", "Sending"
        SENT = "sent", "Sent"
        FAILED = "failed", "Failed"
        UNKNOWN = "unknown", "Not sure"
        DELETED = "deleted", "Deleted"

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="deliveries")
    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name="deliveries")
    topic = models.ForeignKey(
        Topic, null=True, blank=True, on_delete=models.CASCADE, related_name="+"
    )
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.WAITING)
    message_ids = models.JSONField(default=list, blank=True)
    error = models.CharField(max_length=255, blank=True)  # why it isn't there
    note = models.CharField(max_length=255, blank=True)  # why a later edit, pin or delete failed
    pinned = models.BooleanField(default=False)
    tries = models.PositiveSmallIntegerField(default=0)
    not_before = models.DateTimeField(null=True, blank=True)
    claimed_at = models.DateTimeField(null=True, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["chat__title", "pk"]
        default_permissions = ()
        constraints = [
            models.UniqueConstraint(
                fields=["post", "chat", "topic"],
                name="telegram_delivery_once",
                nulls_distinct=False,
            )
        ]

    def __str__(self) -> str:
        return f"delivery {self.pk}"
