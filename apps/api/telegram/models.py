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
        ANSWER = "answer"  # slice 022: a tap under an event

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
        TOO_LATE = "too_late"
        UNKNOWN_EVENT = "unknown_event"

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


LANGUAGES = [("en", "English"), ("hi", "हिन्दी")]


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
    language = models.CharField(max_length=2, choices=LANGUAGES, default="en")  # of automatic posts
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


TEXT_FEATURES = ["bold", "italic", "strikethrough", "link", "ul", "blockquote"]


class Source(models.TextChoices):
    """What the bot writes about by itself (slice 023)."""

    COURSE = "course", "New courses"
    ARTICLE = "article", "New articles"
    QUESTION = "question", "New Answers"
    LESSONS = "lessons", "New lessons"


class Post(ClusterableModel):
    """One message for many chats, or (slice 022) for members themselves. Saving never sends;
    `posts.py` does (FR-014). An event's posts have `event` and `part`, and no text of their own:
    `event_text.py` builds it. An automatic post (slice 023) has a `source`: `auto.py` writes it,
    and its picture is the page's share card."""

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
        STOPPED = "stopped", "Stopped by staff"

    class To(models.TextChoices):
        CHATS = "chats", "Groups and channels"
        MEMBERS = "members", "Members themselves"

    class Part(models.TextChoices):
        NONE = "", "Not of an event"
        ANNOUNCEMENT = "announcement", "Announcement"
        REMINDER_1D = "reminder_1d", "Reminder, a day before"
        REMINDER_1H = "reminder_1h", "Reminder, an hour before"
        REMINDER_OLD = "reminder_old", "Reminder, before the time changed"
        CHANGED = "changed", "Notice of a change"
        CANCELLED = "cancelled", "Notice that it is cancelled"

    to = models.CharField(max_length=8, choices=To.choices, default=To.CHATS)
    # for members: a chat's audience plus {"chats": [chat pk]}; empty = every connected member
    audience = models.JSONField(default=dict, blank=True)
    event = models.ForeignKey(
        "Event", null=True, blank=True, on_delete=models.CASCADE, related_name="posts"
    )
    part = models.CharField(max_length=12, choices=Part.choices, blank=True, default=Part.NONE)
    source = models.CharField(max_length=8, choices=Source.choices, blank=True, default="")
    source_key = models.UUIDField(null=True, blank=True)  # the page's `translation_key`
    follows = models.BooleanField(
        default=False
    )  # the texts follow the page until staff change them
    # what became of a message to members, by `MemberDelivery.Status`; kept when its rows are gone
    counts = models.JSONField(default=dict, blank=True)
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
        features=TEXT_FEATURES,
        help_text="Up to 4,096 characters; up to 1,024 with photos or a document.",
    )
    body_hi = RichTextField(
        "Text in Hindi",
        blank=True,
        features=TEXT_FEATURES,
        help_text="If you like. Members who chose Hindi on the website get this one.",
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
        constraints = [
            # two workers can't announce, remind or call off twice (022 research R4)
            models.UniqueConstraint(
                fields=["event", "part", "to"],
                condition=models.Q(
                    part__in=["announcement", "reminder_1d", "reminder_1h", "cancelled"]
                ),
                name="telegram_event_part_once",
            )
        ]

    def __str__(self) -> str:
        return f"Telegram post {self.pk}"  # the audit log's label: never the text

    @property
    def is_open(self) -> bool:
        """Not sent yet: everything can still change."""
        return self.status in (self.Status.DRAFT, self.Status.SCHEDULED)

    @property
    def is_out(self) -> bool:
        return self.status in (self.Status.SENT, self.Status.PARTLY_FAILED, self.Status.STOPPED)

    @property
    def is_scheduled(self) -> bool:
        return self.status == self.Status.SCHEDULED

    @property
    def for_members(self) -> bool:
        return self.to == self.To.MEMBERS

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
    # of an automatic post, for the chats in Hindi (slice 023)
    label_hi = models.CharField(max_length=40, blank=True)
    url_hi = models.URLField(max_length=500, blank=True)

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
    shown = models.JSONField(null=True, blank=True)  # an event's numbers as last put there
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


# ── Slice 022: messages to members, events, saved texts (specs/022-telegram-events/data-model.md) ─


class MemberDelivery(models.Model):
    """One message to one member. Claimed before it is sent, so they get it once (research R2)."""

    class Status(models.TextChoices):
        WAITING = "waiting", "Waiting"
        SENDING = "sending", "Sending"
        SENT = "sent", "Got it"
        BLOCKED = "blocked", "Blocked the bot"
        OFF = "off", "Turned messages off"
        FAILED = "failed", "Failed"
        UNKNOWN = "unknown", "Not sure"
        STOPPED = "stopped", "Not sent: you stopped it"
        DELETED = "deleted", "Deleted"

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="member_deliveries")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="telegram_messages"
    )
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.WAITING)
    message_ids = models.JSONField(default=list, blank=True)
    error = models.CharField(max_length=255, blank=True)
    note = models.CharField(max_length=255, blank=True)  # why a later edit or delete failed
    tries = models.PositiveSmallIntegerField(default=0)
    not_before = models.DateTimeField(null=True, blank=True)
    claimed_at = models.DateTimeField(null=True, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["pk"]
        default_permissions = ()
        constraints = [
            models.UniqueConstraint(fields=["post", "user"], name="telegram_member_delivery_once")
        ]
        indexes = [models.Index(fields=["post", "status"], name="telegram_member_post_status")]

    def __str__(self) -> str:
        return f"member delivery {self.pk}"


class Event(models.Model):  # type: ignore[django-manager-missing]
    """Something people can come to. Its announcement, reminders and notices are posts with
    `event` and `part` (research R4); `events.py` makes them."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SCHEDULED = "scheduled", "Scheduled"
        ANNOUNCED = "announced", "Announced"
        CANCELLED = "cancelled", "Cancelled"
        DELETED = "deleted", "Deleted everywhere"

    class Language(models.TextChoices):
        ENGLISH = "en", "English"
        HINDI = "hi", "हिन्दी"

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    title = models.CharField("Name", max_length=120)
    starts_at = models.DateTimeField("Starts", help_text="India time.")
    ends_at = models.DateTimeField("Ends", null=True, blank=True, help_text="If you like.")
    place = models.CharField(
        max_length=200, blank=True, help_text="Where, for example “Our centre, room 2”."
    )
    link = models.URLField(
        "Web link",
        max_length=500,
        blank=True,
        help_text="For an online event: the meeting or page. It becomes a button.",
    )
    body = RichTextField("A few words", blank=True, features=TEXT_FEATURES)
    image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name="Picture",
        help_text="If you like. It can't be changed after the announcement.",
    )
    language = models.CharField(
        max_length=2,
        choices=Language.choices,
        default=Language.ENGLISH,
        help_text="For the day, the time and the buttons. Write the name and text in it too.",
    )
    targets = models.JSONField(default=list, blank=True)  # as a post's
    remind_1d = models.BooleanField("Remind a day before", default=True)
    remind_1h = models.BooleanField("Remind an hour before", default=True)
    tell_people = models.BooleanField(
        "Remind people themselves too",
        default=True,
        help_text="Members who tapped Going or Maybe get the last reminder from the bot.",
    )
    status = models.CharField(max_length=9, choices=Status.choices, default=Status.DRAFT)
    announce_at = models.DateTimeField(null=True, blank=True)
    announced_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    # counted from the answers, and kept when those are deleted
    going = models.PositiveIntegerField(default=0)
    maybe = models.PositiveIntegerField(default=0)
    not_going = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-starts_at"]
        verbose_name = "Telegram event"
        default_permissions = ()

    def __str__(self) -> str:
        return f"Telegram event {self.pk}"  # the audit log's label: never the text

    @property
    def is_open(self) -> bool:
        """Not announced yet: everything can still change."""
        return self.status in (self.Status.DRAFT, self.Status.SCHEDULED)

    @property
    def is_scheduled(self) -> bool:
        return self.status == self.Status.SCHEDULED

    @property
    def has_started(self) -> bool:
        return self.starts_at <= timezone.now()

    @property
    def is_over(self) -> bool:
        return (self.ends_at or self.starts_at) <= timezone.now()

    @property
    def is_coming(self) -> bool:
        """Announced, and people can still answer."""
        return self.status == self.Status.ANNOUNCED and not self.has_started

    @property
    def numbers(self) -> list[int]:
        return [self.going, self.maybe, self.not_going]

    @property
    def state(self) -> str:
        """For staff: "Over" is not stored."""
        if self.status == self.Status.ANNOUNCED and self.is_over:
            return "Over"
        return self.get_status_display()


class EventAnswer(models.Model):
    """One person's answer. Of people who aren't connected we keep only a code that can't be read
    back (FR-008), and that only for 30 days."""

    class Answer(models.TextChoices):
        GOING = "going", "Going"
        MAYBE = "maybe", "Maybe"
        NOT_GOING = "not_going", "Can't"

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="answers")
    person = models.CharField(max_length=64)  # `answers.code_of`
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="telegram_event_answers",
    )
    answer = models.CharField(max_length=9, choices=Answer.choices)
    changed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["pk"]
        default_permissions = ()
        constraints = [
            models.UniqueConstraint(fields=["event", "person"], name="telegram_one_answer")
        ]
        indexes = [models.Index(fields=["person"], name="telegram_answer_person")]

    def __str__(self) -> str:
        return f"event answer {self.pk}"


class SavedText(models.Model):
    """A text to start a post or a message from. What is written with it is a copy."""

    name = models.CharField(max_length=80, unique=True)
    body = RichTextField("Text", features=TEXT_FEATURES)
    body_hi = RichTextField("Text in Hindi", blank=True, features=TEXT_FEATURES)
    created_at = models.DateTimeField(default=timezone.now)
    changed_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "saved text"
        default_permissions = ()

    def __str__(self) -> str:
        return self.name


# ── Slice 023: automatic posts (specs/023-automatic-posts/data-model.md) ─────────────────────


class AutoRule(models.Model):
    """What happens when something of this kind is new on the website. `auto.rules` makes the rows
    on first use; staff change them on Telegram → Automatic posts."""

    class Mode(models.TextChoices):
        OFF = "off", "Nothing"
        DRAFT = "draft", "Make a draft, I press send"
        SEND = "send", "Send it by itself"

    kind = models.CharField(max_length=8, choices=Source.choices, unique=True)
    mode = models.CharField(max_length=5, choices=Mode.choices, default=Mode.DRAFT)
    targets = models.JSONField(null=True, blank=True)  # as a post's; null = every chat
    since = models.DateTimeField(default=timezone.now)  # nothing older is new

    class Meta:
        ordering = ["pk"]
        default_permissions = ()

    def __str__(self) -> str:
        return f"automatic posts: {self.get_kind_display()}"


class Noticed(models.Model):
    """A page that was new once. The row stays when its post goes, so it is never new again."""

    kind = models.CharField(max_length=8, choices=Source.choices)
    key = models.UUIDField()  # `translation_key`: all languages of a page are one
    post = models.ForeignKey(
        Post, null=True, blank=True, on_delete=models.SET_NULL, related_name="noticed"
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        default_permissions = ()
        constraints = [
            models.UniqueConstraint(fields=["kind", "key"], name="telegram_noticed_once")
        ]

    def __str__(self) -> str:
        return f"noticed {self.kind} {self.key}"
