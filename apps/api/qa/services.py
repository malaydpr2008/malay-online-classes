"""The rules for suggestions (FR-010 to FR-017; data-model.md's state table, research R6, R10).

Every transition is a conditional UPDATE on the current status, so two staff members deciding at
once can't both win: the second is told it was already handled.
"""

from __future__ import annotations

import logging
import unicodedata
from datetime import timedelta
from typing import Any

from django.db import transaction
from django.utils import timezone

from cms.models import SiteSettings
from engagement.profanity import find_listed
from engagement.services import KEEP

from . import errors
from .models import TEXT_MAX, TITLE_MAX, TITLE_MIN, QuestionPage, QuestionSuggestion

log = logging.getLogger(__name__)

Status = QuestionSuggestion.Status
DUPLICATE_WINDOW = timedelta(minutes=10)
OPEN = (Status.NEW, Status.ACCEPTED)


def clean(raw: str, *, multiline: bool) -> str:
    text = unicodedata.normalize("NFC", raw or "").replace("\r\n", "\n").replace("\r", "\n")
    text = "".join(
        char for char in text if char in KEEP or unicodedata.category(char) not in ("Cc", "Cf")
    ).strip()
    if not multiline:
        text = " ".join(text.split())
    return text


def _key(title: str) -> str:
    return " ".join(title.casefold().split())


def submit(
    user: Any,
    *,
    title: str,
    details: str = "",
    subject: Any = None,
    credit_consent: bool = False,
    language: str = "en",
) -> tuple[QuestionSuggestion, bool]:
    """A new suggestion, or the same one again for a repeat within 10 minutes (R10)."""
    title = clean(title, multiline=False)
    details = clean(details, multiline=True)
    if not TITLE_MIN <= len(title) <= TITLE_MAX:
        raise errors.invalid_title()
    if len(details) > TEXT_MAX:
        raise errors.invalid_details()
    recent = QuestionSuggestion.objects.filter(
        user=user, created_at__gte=timezone.now() - DUPLICATE_WINDOW
    )
    for row in recent:
        if _key(row.title) == _key(title):
            return row, False
    words = find_listed(f"{title}\n{details}", SiteSettings.load().blocked_words)
    suggestion = QuestionSuggestion.objects.create(
        user=user,
        title=title,
        details=details,
        subject=subject,
        credit_consent=credit_consent,
        language=language if language in QuestionSuggestion.Language.values else "en",
        flagged_words=words,
    )
    return suggestion, True


def _move(suggestion_id: int, allowed: tuple[str, ...], **changes: Any) -> QuestionSuggestion:
    """Locked read, then a normal save, so auditlog sees the change (R16)."""
    with transaction.atomic():
        suggestion = QuestionSuggestion.objects.select_for_update().filter(pk=suggestion_id).first()
        if suggestion is None or suggestion.status not in allowed:
            raise errors.not_allowed()
        for name, value in changes.items():
            setattr(suggestion, name, value)
        suggestion.save()
    return suggestion


def withdraw(user: Any, suggestion_id: int) -> QuestionSuggestion:
    if not QuestionSuggestion.objects.filter(pk=suggestion_id, user=user).exists():
        raise errors.not_allowed()
    return _move(suggestion_id, (Status.NEW,), status=Status.WITHDRAWN)


def set_credit(suggestion: QuestionSuggestion, consent: bool) -> QuestionSuggestion:
    if suggestion.status == Status.WITHDRAWN:
        raise errors.not_allowed()
    suggestion.credit_consent = consent
    suggestion.save(update_fields=["credit_consent", "updated_at"])
    return suggestion


def _decided(actor: Any) -> dict[str, Any]:
    return {"decided_by": actor, "decided_at": timezone.now()}


def accept(suggestion_id: int, actor: Any) -> QuestionSuggestion:
    return _move(suggestion_id, (Status.NEW,), status=Status.ACCEPTED, **_decided(actor))


def decline(
    suggestion_id: int,
    actor: Any,
    reason: str,
    note: str = "",
    question: QuestionPage | None = None,
) -> QuestionSuggestion:
    if reason not in QuestionSuggestion.DeclineReason.values:
        raise errors.not_allowed()
    return _move(
        suggestion_id,
        OPEN,
        status=Status.DECLINED,
        decline_reason=reason,
        staff_note=clean(note, multiline=True)[:500],
        question=question,
        **_decided(actor),
    )


def reopen(suggestion_id: int, actor: Any) -> QuestionSuggestion:
    return _move(
        suggestion_id,
        (Status.DECLINED,),
        status=Status.NEW,
        decline_reason="",
        staff_note="",
        question=None,
        **_decided(actor),
    )


def mark_answered(page: QuestionPage) -> QuestionSuggestion | None:
    """A Question made from a suggestion was published (FR-013): answered, once, and emailed."""
    if page.source_suggestion_id is None:
        return None
    try:
        suggestion = _move(page.source_suggestion_id, OPEN, status=Status.ANSWERED, question=page)
    except errors.QaError:
        return None  # already answered, declined or withdrawn: nothing to do
    transaction.on_commit(lambda: _send_answered(suggestion.pk))
    return suggestion


def _send_answered(suggestion_id: int) -> None:
    from .tasks import notify_answered

    try:
        notify_answered.delay(suggestion_id)
    except Exception:  # a broker outage must never fail publishing (R9)
        log.exception("could not queue the answered email for suggestion %s", suggestion_id)
