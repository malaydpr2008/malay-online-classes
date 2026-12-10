"""A message on its way to members themselves (slice 022 research R2, R3).

Starting it makes one row per member. The task then works in batches of about ten seconds, so
emails and posts never wait long for a worker: it claims some rows, asks again whether each person
wants messages, sends with a few threads (one answer takes 100 to 200 ms) and writes down what
became of each. Threads only talk to Telegram; the database stays in the main one.
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from typing import Any

from django.core.cache import cache
from django.db import transaction
from django.db.models import Count, F, Q
from django.utils import timezone

from . import audience, client, delivery, limits, reasons
from .delivery import LONGEST_WAIT, Incomplete, Message
from .models import MemberDelivery, Post, TelegramAccount
from .tasks import RETRY_DELAYS

Status = MemberDelivery.Status
CHUNK = 40  # claimed at once: what a worker that dies leaves as "not sure"
THREADS = 8
BATCH_SECONDS = 10
CHANGED_AT_ONCE = 200
LOCK_SECONDS = 180  # longer than a batch with an upload
GONE = "This person's Telegram account can't be reached any more."

Call = tuple[str, dict[str, Any], client.Files]


def prepare(post: Post) -> None:
    """A row for everybody who gets it, as it is now."""
    people = audience.receivers(post).order_by("pk").values_list("user_id", flat=True)
    MemberDelivery.objects.bulk_create(
        [MemberDelivery(post=post, user_id=pk) for pk in people],
        batch_size=1000,
        ignore_conflicts=True,
    )


# ── Sending ──────────────────────────────────────────────────────────────────────────────────


def _lock(post_pk: int) -> str:
    return f"telegram:members:{post_pk}"


def run(post_pk: int) -> float | None:
    """Sends for about ten seconds; the seconds until it goes on, or None when there is no more
    for this worker to do."""
    if not cache.add(_lock(post_pk), 1, LOCK_SECONDS):
        return None  # another worker is on it: two would only take turns from other work
    try:
        return _run(post_pk)
    finally:
        cache.delete(_lock(post_pk))


def _run(post_pk: int) -> float | None:
    post = (
        Post.objects.select_related("event")
        .filter(pk=post_pk, status=Post.Status.SENDING, to=Post.To.MEMBERS)
        .first()
    )
    if post is None:
        return None
    waiting = post.member_deliveries.filter(status=Status.WAITING)
    try:
        messages = _messages(post)
    except Incomplete as error:
        waiting.update(status=Status.FAILED, error=str(error))
        tally(post_pk)
        delivery.finish(post_pk)
        return None
    until = time.monotonic() + BATCH_SECONDS
    while time.monotonic() < until:
        uploading = bool(messages["en"].files)
        rows = _claim(post, 1 if uploading else CHUNK)
        if not rows:
            break
        pause = _send(post, rows, messages)
        tally(post_pk)
        if pause:
            return pause
        if uploading and post.sent_files:
            messages = _messages(post)  # everybody else gets what the first upload made
    times = waiting.order_by("not_before").values_list("not_before", flat=True)
    if not times.exists():
        delivery.finish(post_pk)
        return None
    if waiting.filter(not_before=None).exists():
        return 0.1
    first = times.first()
    return max(1.0, (first - timezone.now()).total_seconds()) if first else 1.0


def _messages(post: Post) -> dict[str, Message]:
    english = delivery.build(post)
    return {"en": english, "hi": delivery.build(post, "hi") if post.body_hi else english}


@transaction.atomic
def _claim(post: Post, amount: int) -> list[MemberDelivery]:
    now = timezone.now()
    rows = list(
        post.member_deliveries.select_for_update(skip_locked=True)
        .filter(Q(not_before=None) | Q(not_before__lte=now), status=Status.WAITING)
        .order_by("pk")[:amount]
    )
    MemberDelivery.objects.filter(pk__in=[row.pk for row in rows]).update(
        status=Status.SENDING, claimed_at=now, tries=F("tries") + 1
    )
    return rows


def _accounts(rows: list[MemberDelivery]) -> dict[int, TelegramAccount]:
    found = TelegramAccount.objects.select_related("user").filter(
        user__in=[row.user_id for row in rows]
    )
    return {account.user_id: account for account in found}


def _turn() -> None:
    while wait := limits.wait_for_member():
        time.sleep(wait)
    while wait := limits.wait_for_turn():
        time.sleep(wait)


def _ask(call: Call, tg_user_id: int) -> Any:
    """Telegram's answer, or its error; runs in a thread, so nothing here may use the database."""
    method, params, files = call
    _turn()
    try:
        return client.call(method, files=files or None, chat_id=tg_user_id, **params)
    except client.TelegramError as error:
        return error


def _send(post: Post, rows: list[MemberDelivery], messages: dict[str, Message]) -> float:
    """What became of each is saved; the seconds Telegram asks everybody to wait, or 0."""
    accounts = _accounts(rows)
    jobs: list[tuple[MemberDelivery, TelegramAccount, Call]] = []
    for row in rows:
        account = accounts.get(row.user_id)
        if account is None or not account.can_message:
            # they may have stopped, blocked us or left since it was started (FR-014)
            row.status = Status.BLOCKED if account and account.blocked_at else Status.OFF
        else:
            message = messages.get(account.user.preferred_language, messages["en"])
            jobs.append((row, account, (message.method, message.params, message.files)))
    with ThreadPoolExecutor(THREADS) as pool:
        answers = list(pool.map(lambda job: _ask(job[2], job[1].tg_user_id), jobs))
    pause = 0.0
    for (row, account, _), answer in zip(jobs, answers, strict=True):
        if isinstance(answer, client.TelegramError):
            pause = max(pause, _failed(row, account, answer))
        else:
            _arrived(post, row, answer)
    MemberDelivery.objects.bulk_update(
        rows, ["status", "message_ids", "error", "tries", "not_before", "sent_at"]
    )
    return pause


def _arrived(post: Post, row: MemberDelivery, result: Any) -> None:
    items = result if isinstance(result, list) else [result]
    row.status, row.error, row.sent_at = Status.SENT, "", timezone.now()
    row.message_ids = [int(item["message_id"]) for item in items]
    row.tries += 1
    if not post.sent_files and (found := delivery.file_ids(result)):
        post.sent_files = found
        Post.objects.filter(pk=post.pk).update(sent_files=found)


def _failed(row: MemberDelivery, account: TelegramAccount, error: client.TelegramError) -> float:
    now = timezone.now()
    if isinstance(error, client.Blocked):
        TelegramAccount.objects.filter(pk=account.pk, blocked_at=None).update(blocked_at=now)
        row.status = Status.BLOCKED
        return 0.0
    if isinstance(error, client.RetryAfter) and error.seconds <= LONGEST_WAIT:
        # being slowed down isn't a failed try
        row.status, row.not_before = Status.WAITING, now + timedelta(seconds=error.seconds)
        return float(error.seconds)
    row.tries += 1
    if isinstance(error, client.Outage):
        if error.maybe_done:
            row.status, row.error = Status.UNKNOWN, reasons.NO_ANSWER_MEMBER
            return 0.0
        if row.tries <= len(RETRY_DELAYS):
            later = timedelta(seconds=RETRY_DELAYS[row.tries - 1])
            row.status, row.not_before = Status.WAITING, now + later
            return 0.0
    row.status, row.error = Status.FAILED, _plain(error)
    return 0.0


def _plain(error: client.TelegramError) -> str:
    return GONE if "chat not found" in error.reason.lower() else reasons.plain(error)


def tally(post_pk: int) -> dict[str, int]:
    """How many are where, kept on the post: the lists show it, and it outlives the rows."""
    rows = MemberDelivery.objects.filter(post_id=post_pk).order_by().values("status")
    counts = {row["status"]: row["number"] for row in rows.annotate(number=Count("pk"))}
    Post.objects.filter(pk=post_pk).update(counts=counts)
    return counts


def stop(post: Post) -> None:
    """Nobody further gets it. The few being sent at this moment still do."""
    post.member_deliveries.filter(status=Status.WAITING).update(status=Status.STOPPED)
    tally(post.pk)


# ── After it was sent: correct, delete everywhere (FR-019) ───────────────────────────────────


def change(post_pk: int, action: str, after: int = 0) -> int | None:
    """`edit` or `delete` for the next 200 members behind row `after`; where to go on, or None."""
    post = Post.objects.select_related("event").get(pk=post_pk)
    out = post.member_deliveries.filter(status=Status.SENT)
    rows = list(out.filter(pk__gt=after).order_by("pk")[:CHANGED_AT_ONCE])
    if not rows:
        counts = tally(post_pk)
        if action == "delete" and not counts.get(Status.SENT):
            Post.objects.filter(pk=post_pk).update(
                status=Post.Status.DELETED, failures_seen_at=timezone.now()
            )
        return None
    corrections = {language: delivery.correction(post, language) for language in ("en", "hi")}
    accounts = _accounts(rows)
    jobs: list[tuple[MemberDelivery, TelegramAccount, Call]] = []
    for row in rows:
        account = accounts.get(row.user_id)
        if account is None or not row.message_ids:
            continue
        if action == "delete":
            call: Call = ("deleteMessages", {"message_ids": row.message_ids}, {})
        else:
            method, params = corrections.get(account.user.preferred_language, corrections["en"])
            call = (method, {"message_id": row.message_ids[0], **params}, {})
        jobs.append((row, account, call))
    with ThreadPoolExecutor(THREADS) as pool:
        answers = list(pool.map(lambda job: _change(job[2], job[1].tg_user_id), jobs))
    for (row, _, _), answer in zip(jobs, answers, strict=True):
        if isinstance(answer, client.TelegramError):
            same = "message is not modified" in answer.reason.lower()
            row.note = "" if same else _plain(answer)
        else:
            row.note = ""
            row.status = Status.DELETED if action == "delete" else row.status
    MemberDelivery.objects.bulk_update(rows, ["status", "note"])
    return rows[-1].pk


def _change(call: Call, tg_user_id: int) -> Any:
    """These calls can be repeated safely, so a short wait or a lost answer is tried again."""
    for _ in range(2):
        answer = _ask(call, tg_user_id)
        if isinstance(answer, client.RetryAfter) and answer.seconds <= delivery.PATIENCE:
            time.sleep(answer.seconds)
        elif isinstance(answer, client.Outage):
            time.sleep(1)
        else:
            return answer
    return _ask(call, tg_user_id)
