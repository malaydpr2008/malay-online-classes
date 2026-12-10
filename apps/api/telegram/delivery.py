"""A post on its way to each chat (slice 021 research R6, R7).

One task walks the post's deliveries. A row is claimed with one UPDATE before its chat is called,
so two presses or two workers can't send it twice; a row whose answer never came is `unknown` and
is never repeated by itself.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone

from . import client, limits, markup, reasons
from .models import Delivery, Post
from .tasks import RETRY_DELAYS

Status = Delivery.Status
PHOTO_SPEC = "max-2560x2560|format-jpeg|jpegquality-85"
LONGEST_WAIT = 3600  # give a chat up when Telegram asks for more
PATIENCE = 30  # an edit, pin or delete waits this long at most


class Incomplete(Exception):
    """The post can't be sent as it is; the message says why, in plain words."""


@dataclass
class Message:
    method: str
    params: dict[str, Any]
    files: client.Files = field(default_factory=dict)
    count: int = 1  # how many messages Telegram makes of it


# ── What is sent ─────────────────────────────────────────────────────────────────────────────


def keyboard(post: Post) -> dict[str, Any] | None:
    rows = [[{"text": button.label, "url": button.url}] for button in post.buttons.all()]
    return {"inline_keyboard": rows} if rows else None


def _caption(post: Post) -> dict[str, Any]:
    body = markup.convert(post.body)
    return {"caption": body.html, "parse_mode": "HTML"} if body.plain else {}


def _photo_files(post: Post) -> client.Files:
    files: client.Files = {}
    for index, photo in enumerate(post.photos.all()):
        if photo.image is None:
            raise Incomplete("One of its photos was deleted from the library.")
        try:
            rendition = photo.image.get_rendition(PHOTO_SPEC)
            with rendition.file.open("rb") as file:
                files[f"photo{index}"] = (f"photo{index}.jpg", file.read())
        except OSError:
            raise Incomplete("One of its photos couldn't be read from the library.") from None
    if not files:
        raise Incomplete("It has no photo.")
    return files


def _photos(post: Post) -> Message:
    files = {} if post.sent_files else _photo_files(post)
    media = post.sent_files or [f"attach://{name}" for name in files]
    if len(media) == 1:
        return Message("sendPhoto", {"photo": media[0], **_caption(post)}, files)
    items: list[dict[str, Any]] = [{"type": "photo", "media": item} for item in media]
    items[0].update(_caption(post))  # Telegram shows the first one's caption under the album
    return Message("sendMediaGroup", {"media": items}, files, count=len(items))


def _document(post: Post) -> Message:
    if post.sent_files:
        return Message("sendDocument", {"document": post.sent_files[0], **_caption(post)})
    if post.document is None:
        raise Incomplete("It has no document, or it was deleted from the library.")
    try:
        with post.document.file.open("rb") as file:
            files = {"file0": (post.document.filename, file.read())}
    except OSError:
        raise Incomplete("Its document couldn't be read from the library.") from None
    return Message("sendDocument", {"document": "attach://file0", **_caption(post)}, files)


def _poll(post: Post) -> Message:
    params: dict[str, Any] = {
        "question": post.question,
        "options": [{"text": answer} for answer in post.answers],
        "is_anonymous": True,
    }
    if post.kind == Post.Kind.QUIZ:
        params |= {"type": "quiz", "correct_option_ids": [(post.correct or 1) - 1]}
        if post.explanation:
            params["explanation"] = post.explanation
    elif post.multiple:
        params["allows_multiple_answers"] = True
    return Message("sendPoll", params)


def build(post: Post) -> Message:
    if post.kind == Post.Kind.PHOTOS:
        message = _photos(post)
    elif post.kind == Post.Kind.DOCUMENT:
        message = _document(post)
    elif post.kind in (Post.Kind.POLL, Post.Kind.QUIZ):
        message = _poll(post)
    else:
        body = markup.convert(post.body)
        if not body.plain:
            raise Incomplete("It has no text.")
        message = Message("sendMessage", {"text": body.html, "parse_mode": "HTML"})
    if post.silent:
        message.params["disable_notification"] = True
    buttons = keyboard(post)
    if buttons and message.method != "sendMediaGroup":
        message.params["reply_markup"] = buttons
    return message


def put(message: Message, tg_chat_id: int, thread_id: int | None = None) -> Any:
    """One call to Telegram for one chat."""
    params = dict(message.params)
    if thread_id:
        params["message_thread_id"] = thread_id
    return client.call(message.method, files=message.files or None, chat_id=tg_chat_id, **params)


def _file_ids(result: Any) -> list[str]:
    found = []
    for item in result if isinstance(result, list) else [result]:
        if item.get("photo"):
            found.append(item["photo"][-1]["file_id"])  # the largest size
        elif item.get("document"):
            found.append(item["document"]["file_id"])
    return found


# ── Sending ──────────────────────────────────────────────────────────────────────────────────


def _ready(now: datetime) -> Q:
    return Q(status=Status.WAITING) & (Q(not_before=None) | Q(not_before__lte=now))


def run(post_pk: int) -> float | None:
    """Sends to every chat that is ready; the seconds until another one will be, or None."""
    post = Post.objects.filter(pk=post_pk, status=Post.Status.SENDING).first()
    if post is None:
        return None
    waiting = post.deliveries.filter(status=Status.WAITING)
    try:
        message = build(post)
    except Incomplete as error:
        waiting.update(status=Status.FAILED, error=str(error))
        finish(post_pk)
        return None
    for row in post.deliveries.filter(_ready(timezone.now())).select_related("chat", "topic"):
        _deliver(post, row, message)
        if message.files and post.sent_files:
            message = build(post)  # the next chats reuse what the first one uploaded
    times = list(waiting.all().values_list("not_before", flat=True))
    if not times:
        finish(post_pk)
        return None
    now = timezone.now()
    return max(1.0, min((later - now).total_seconds() if later else 1.0 for later in times))


def _deliver(post: Post, row: Delivery, message: Message) -> None:
    mine = Delivery.objects.filter(pk=row.pk, status=Status.WAITING)
    now = timezone.now()
    if wait := limits.wait_for_group(row.chat.tg_chat_id, message.count):
        mine.update(not_before=now + timedelta(seconds=wait))
        return
    if not mine.update(status=Status.SENDING, claimed_at=now, tries=F("tries") + 1):
        return  # another worker has it
    if row.chat.removed_at is not None:
        _set(row, status=Status.FAILED, error=reasons.REMOVED)
        return
    if turn := limits.wait_for_turn(message.count):
        time.sleep(turn)
    tries = row.tries + 1
    try:
        result = put(message, row.chat.tg_chat_id, row.topic.thread_id if row.topic else None)
    except client.RetryAfter as error:
        if error.seconds > LONGEST_WAIT:
            _set(row, status=Status.FAILED, error=reasons.plain(error))
        else:
            _wait(row, error.seconds, tries=row.tries)  # being slowed down isn't a failed try
    except client.Outage as error:
        if error.maybe_done:
            _set(row, status=Status.UNKNOWN, error=reasons.NO_ANSWER)
        elif tries > len(RETRY_DELAYS):
            _set(row, status=Status.FAILED, error=reasons.plain(error))
        else:
            _wait(row, RETRY_DELAYS[tries - 1], tries=tries)
    except client.TelegramError as error:
        _set(row, status=Status.FAILED, error=reasons.plain(error))
    else:
        _sent(post, row, result)


def _set(row: Delivery, **changes: Any) -> None:
    Delivery.objects.filter(pk=row.pk).update(**changes)
    for name, value in changes.items():
        setattr(row, name, value)


def _wait(row: Delivery, seconds: int, tries: int) -> None:
    later = timezone.now() + timedelta(seconds=seconds)
    _set(row, status=Status.WAITING, not_before=later, tries=tries)


def _sent(post: Post, row: Delivery, result: Any) -> None:
    items = result if isinstance(result, list) else [result]
    _set(
        row,
        status=Status.SENT,
        message_ids=[int(item["message_id"]) for item in items],
        sent_at=timezone.now(),
        error="",
        note="",
    )
    if not post.sent_files and (found := _file_ids(result)):
        post.sent_files = found
        Post.objects.filter(pk=post.pk).update(sent_files=found)
    if post.pin:
        _one_change(post, row, "pin")


@transaction.atomic
def finish(post_pk: int) -> None:
    """Every chat has its answer: what became of the post as a whole."""
    post = Post.objects.select_for_update().get(pk=post_pk)
    states = set(post.deliveries.values_list("status", flat=True))
    if post.status != Post.Status.SENDING or states & {Status.WAITING, Status.SENDING}:
        return
    if states & {Status.FAILED, Status.UNKNOWN}:
        arrived = states & {Status.SENT, Status.DELETED}
        post.status = Post.Status.PARTLY_FAILED if arrived else Post.Status.FAILED
    else:
        post.status = Post.Status.SENT
    post.sent_at = post.sent_at or timezone.now()
    post.failures_seen_at = None
    post.save(update_fields=["status", "sent_at", "failures_seen_at"])


# ── After it was sent: correct, pin, unpin, delete everywhere (FR-018) ────────────────────────


def change(post_pk: int, action: str) -> None:
    post = Post.objects.get(pk=post_pk)
    out = post.deliveries.filter(status=Status.SENT)
    for row in out.select_related("chat", "topic"):
        _one_change(post, row, action)
    if action == "delete" and not out.all().exists():
        post.status, post.failures_seen_at = Post.Status.DELETED, timezone.now()
        post.save(update_fields=["status", "failures_seen_at"])


def _patiently(call: Callable[[], Any]) -> None:
    """These calls can be repeated safely, so a short wait or a lost answer is tried again."""
    for _ in range(2):
        if turn := limits.wait_for_turn():
            time.sleep(turn)
        try:
            call()
            return
        except client.RetryAfter as error:
            if error.seconds > PATIENCE:
                raise
            time.sleep(error.seconds)
        except client.Outage:
            time.sleep(1)
    call()


def _one_change(post: Post, row: Delivery, action: str) -> None:
    if not row.message_ids:
        return
    chat_id, first = row.chat.tg_chat_id, row.message_ids[0]
    calls: dict[str, Callable[[], Any]] = {
        "pin": lambda: client.call(
            "pinChatMessage", chat_id=chat_id, message_id=first, disable_notification=post.silent
        ),
        "unpin": lambda: client.call("unpinChatMessage", chat_id=chat_id, message_id=first),
        "delete": lambda: client.call(
            "deleteMessages", chat_id=chat_id, message_ids=row.message_ids
        ),
        "edit": lambda: _correct(post, chat_id, first),
    }
    results: dict[str, dict[str, Any]] = {
        "pin": {"pinned": True},
        "unpin": {"pinned": False},
        "delete": {"pinned": False, "status": Status.DELETED},
        "edit": {},
    }
    try:
        _patiently(calls[action])
    except client.TelegramError as error:
        if "message is not modified" not in error.reason.lower():
            _set(row, note=reasons.plain(error))
            return
    _set(row, note="", **results[action])


def _correct(post: Post, chat_id: int, message_id: int) -> None:
    where: dict[str, Any] = {"chat_id": chat_id, "message_id": message_id}
    buttons: dict[str, Any] = {}
    if len(post.sent_files) < 2:  # an album has no buttons
        buttons = {"reply_markup": keyboard(post) or {"inline_keyboard": []}}
    if post.kind in (Post.Kind.POLL, Post.Kind.QUIZ):
        client.call("editMessageReplyMarkup", **where, **buttons)
    elif post.kind == Post.Kind.TEXT:
        body = markup.convert(post.body)
        client.call("editMessageText", **where, text=body.html, parse_mode="HTML", **buttons)
    else:
        caption = _caption(post) or {"caption": ""}
        client.call("editMessageCaption", **where, **caption, **buttons)
