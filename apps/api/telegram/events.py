"""What staff and the minute beat do with an event (slice 022 US1, research R4). An event's
announcement, reminders and notices are posts: `posts.py` sends them, `event_text.py` words them."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from django.db import transaction
from django.utils import timezone

from accounts.models import User

from . import answers, audience, delivery, event_text, posts
from .models import Event, EventAnswer, Post
from .posts import NotNow, Target
from .tasks import event_to_me

Status = Event.Status
Part = Post.Part
To = Post.To
# the nearest to the start first: only the latest one that is due goes out
REMINDERS = (
    (Part.REMINDER_1H, timedelta(hours=1), "remind_1h", "An hour before"),
    (Part.REMINDER_1D, timedelta(days=1), "remind_1d", "A day before"),
)
BUSY = "It is going out right now. Try again in a minute."
STARTED = "The event has already started."


def announcement_of(event: Event) -> Post:
    """Not saved: the announcement as it would be now, for the preview and the form."""
    return _new(event, Part.ANNOUNCEMENT, To.CHATS)


def _new(event: Event, part: str, to: str) -> Post:
    photo = part == Part.ANNOUNCEMENT and event.image is not None
    return Post(
        event=event,
        part=part,
        to=to,
        kind=Post.Kind.PHOTOS if photo else Post.Kind.TEXT,
        author=event.author,
        targets=event.targets if to == To.CHATS else [],
    )


def targets_of(event: Event) -> list[Target]:
    return posts.targets_of(Post(targets=event.targets))


def _locked(event: Event) -> Event:
    return Event.objects.select_for_update().get(pk=event.pk)


def _open(event: Event) -> Event:
    found = _locked(event)
    if not found.is_open:
        raise NotNow("This event was already announced.")
    return found


def _check(event: Event) -> None:
    if event.has_started:
        raise NotNow("Its time has passed. Press “Change” to set a new one.")
    if not targets_of(event):
        raise NotNow("Choose at least one chat first.")
    try:
        delivery.build(announcement_of(event))
    except delivery.Incomplete as error:
        raise NotNow(str(error)) from None


def busy(event: Event) -> bool:
    """A part of it is on its way to the chats: it can't be corrected until it is there."""
    return event.posts.filter(to=To.CHATS, status=Post.Status.SENDING).exists()


def _send(event: Event, part: str, to: str) -> bool:
    """Once per event for the announcement, each reminder and the cancellation: the database
    refuses a second one, whoever is faster. False when there is nobody, or it exists."""
    post = _new(event, part, to)
    if to == To.MEMBERS and not audience.receivers(post).exists():
        return False
    if part == Part.CHANGED:  # every change may be told
        post.save()
    else:
        post, created = Post.objects.get_or_create(
            event=event,
            part=part,
            to=to,
            defaults={"kind": post.kind, "author": post.author, "targets": post.targets},
        )
        if not created:
            return False
    posts.start(post)
    return True


# ── Announcing ───────────────────────────────────────────────────────────────────────────────


@transaction.atomic
def announce(event: Event) -> None:
    event = _open(event)
    _check(event)
    _announce(event)


def _announce(event: Event) -> None:
    event.status, event.announce_at = Status.ANNOUNCED, None
    event.announced_at = timezone.now()
    event.save(update_fields=["status", "announce_at", "announced_at"])
    _send(event, Part.ANNOUNCEMENT, To.CHATS)


@transaction.atomic
def schedule(event: Event, when: datetime) -> None:
    event = _open(event)
    _check(event)
    if when <= timezone.now():
        raise NotNow("That time has passed. Choose a later one, or announce it now.")
    if when >= event.starts_at:
        raise NotNow("That is after the event starts. Choose an earlier time.")
    event.status, event.announce_at = Status.SCHEDULED, when
    event.save(update_fields=["status", "announce_at"])


@transaction.atomic
def unschedule(event: Event) -> None:
    event = _open(event)
    event.status, event.announce_at = Status.DRAFT, None
    event.save(update_fields=["status", "announce_at"])


def show_me(event: Event, user: User) -> None:
    account = posts.own_account(user)
    event_to_me.delay(event.pk, account.pk)


# ── After the announcement ───────────────────────────────────────────────────────────────────


def _correct_all(event: Event) -> None:
    shown = (*event_text.TAPPED, Part.REMINDER_OLD)
    for post in event.posts.filter(to=To.CHATS, part__in=shown).order_by("pk"):
        if post.is_out:
            posts.change(post, "edit")


def corrected(event: Event) -> None:
    """Staff changed an announced event and saved it: every chat follows, and a reminder that
    went out for the old time can go again for the new one (FR-012)."""
    now = timezone.now()
    for part, before, _, _ in REMINDERS:
        if event.starts_at - before > now:
            event.posts.filter(part=part).update(part=Part.REMINDER_OLD)
    _correct_all(event)


def _announced(event: Event) -> Event:
    """Locked and still to come, with nothing on its way."""
    event = _locked(event)
    if event.status != Status.ANNOUNCED:
        raise NotNow("This event isn't announced.")
    if event.has_started:
        raise NotNow(STARTED)
    if busy(event):
        raise NotNow(BUSY)
    return event


@transaction.atomic
def notice(event: Event) -> None:
    """A short "Changed" for the chats and for those who said Going or Maybe."""
    event = _announced(event)
    for to in To.values:
        _send(event, Part.CHANGED, to)


@transaction.atomic
def cancel(event: Event, *, tell: bool = True) -> None:
    event = _announced(event)
    event.status, event.cancelled_at = Status.CANCELLED, timezone.now()
    event.save(update_fields=["status", "cancelled_at"])
    for post in event.posts.filter(to=To.MEMBERS, status=Post.Status.SENDING):
        posts.stop(post)  # a reminder still going out to people
    _correct_all(event)
    if tell:
        for to in To.values:
            _send(event, Part.CANCELLED, to)


@transaction.atomic
def delete(event: Event) -> None:
    """Everything it sent leaves the chats, as far as Telegram lets us; the answers go too."""
    event = _locked(event)
    if event.is_open:
        raise NotNow("It was never announced.")
    if busy(event):
        raise NotNow(BUSY)
    event.status = Status.DELETED
    event.save(update_fields=["status"])
    for post in event.posts.all():
        if post.for_members and post.status == Post.Status.SENDING:
            posts.stop(post)
            post.refresh_from_db()
        if posts.can_delete(post):
            posts.change(post, "delete")
    event.answers.all().delete()


def left_in_chats(event: Event) -> bool:
    """Telegram refused to delete something."""
    out = (Post.Status.SENT, Post.Status.PARTLY_FAILED)
    return event.posts.filter(to=To.CHATS, status__in=out).exists()


# ── The minute beat ──────────────────────────────────────────────────────────────────────────


def due() -> None:
    now = timezone.now()
    ready = Event.objects.filter(status=Status.SCHEDULED, announce_at__lte=now)
    coming = Event.objects.filter(
        status=Status.ANNOUNCED, starts_at__gt=now, starts_at__lte=now + timedelta(days=1)
    )
    for event_pk in [*ready.values_list("pk", flat=True), *coming.values_list("pk", flat=True)]:
        with transaction.atomic():
            event = Event.objects.select_for_update(skip_locked=True).filter(pk=event_pk).first()
            if event is None:
                continue
            if event.status == Status.SCHEDULED:
                _announce_due(event)
            elif event.is_coming:
                _remind(event, now)


def _announce_due(event: Event) -> None:
    if event.has_started:  # the server was off until after the start
        event.status, event.announce_at = Status.DRAFT, None
        event.save(update_fields=["status", "announce_at"])
    else:
        _announce(event)


def _remind(event: Event, now: datetime) -> None:
    """The latest reminder that is due, unless its time was before the announcement (FR-010).
    The last one also goes to those who said Going or Maybe (FR-011)."""
    wanted = [reminder for reminder in REMINDERS if getattr(event, reminder[2])]
    for index, (part, before, _, _) in enumerate(wanted):
        at = event.starts_at - before
        if at > now:
            continue
        if event.announced_at is not None and event.announced_at < at:
            now_sent = _send(event, part, To.CHATS)
            if now_sent and index == 0 and event.tell_people:
                _send(event, part, To.MEMBERS)
        return


# ── What its page shows ──────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Reminder:
    label: str
    at: datetime
    state: str  # off · waiting · sent · too_late
    people: bool  # also to those who said Going or Maybe


def reminders(event: Event) -> list[Reminder]:
    """Earliest first."""
    now = timezone.now()
    sent = set(event.posts.filter(to=To.CHATS).values_list("part", flat=True))
    last = next((part for part, _, flag, _ in REMINDERS if getattr(event, flag)), None)
    found = []
    for part, before, flag, label in REMINDERS:
        at = event.starts_at - before
        if part in sent:
            state = "sent"
        elif not getattr(event, flag):
            state = "off"
        elif at <= (event.announced_at or now):
            state = "too_late"
        else:
            state = "waiting"
        found.append(Reminder(label, at, state, part == last and event.tell_people))
    return found[::-1]


@dataclass(frozen=True)
class Answered:
    label: str
    number: int
    people: list[User]
    others: int  # tapped without being connected: never known by name


def answered(event: Event) -> list[Answered]:
    rows = event.answers.select_related("user").order_by("changed_at")
    by_answer: dict[str, list[EventAnswer]] = {name: [] for name in EventAnswer.Answer.values}
    for row in rows:
        by_answer[row.answer].append(row)
    counted = answers.all_there(event)  # else visitors' answers are deleted; the totals stay
    found = []
    for name, total in zip(by_answer, event.numbers, strict=True):
        people = [row.user for row in by_answer[name] if row.user is not None]
        number = len(by_answer[name]) if counted else total
        label = EventAnswer.Answer(name).label
        found.append(Answered(str(label), number, people, number - len(people)))
    return found
