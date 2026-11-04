"""The progress rules (FR-004, FR-007-FR-009). Every client goes through these."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from django.db import IntegrityError, transaction
from django.utils import timezone

from accounts.models import User
from courses.models import AUTO_COMPLETE_AT, LessonKind
from courses.public import lesson_facts, public_lessons_by_key

from .models import LessonProgress


def _locked_row(user: User, lesson_pk: int) -> LessonProgress:
    """The row, locked until the transaction ends: two tabs can report at once (research R4)."""
    row = LessonProgress.objects.select_for_update().filter(user=user, lesson_id=lesson_pk).first()
    if row is not None:
        return row
    try:
        with transaction.atomic():
            return LessonProgress.objects.create(
                user=user, lesson_id=lesson_pk, last_touched_at=timezone.now()
            )
    except IntegrityError:  # the other tab created it first
        return LessonProgress.objects.select_for_update().get(user=user, lesson_id=lesson_pk)


def measured(facts: dict[str, Any], position: int, percent: int) -> tuple[int, int]:
    """(position, percent) as the server sees them (research R5): a stored video duration beats the
    client's number, a resource lesson has nothing to measure, an article reports its depth."""
    kind = facts["kind"]
    if kind == LessonKind.RESOURCE:
        return 0, 0
    if kind == LessonKind.VIDEO and facts["duration"] > 0:
        position = min(position, int(facts["duration"]))
        return position, min(100, int(position * 100 / facts["duration"]))
    if kind == LessonKind.ARTICLE:
        return min(position, 100), percent
    return position, percent


def report(user: User, facts: dict[str, Any], position: int, percent: int) -> LessonProgress:
    """One progress report. Completion is decided from this report, not the stored one (FR-004)."""
    position, reported = measured(facts, position, percent)
    threshold = AUTO_COMPLETE_AT[facts["kind"]]
    now = timezone.now()
    with transaction.atomic():
        row = _locked_row(user, facts["pk"])
        row.position = position
        row.percent = max(row.percent, reported)
        row.last_touched_at = now
        if row.completed_at is None and threshold is not None and reported >= threshold:
            row.completed_at = now
        row.save()
    return row


def merge(user: User, entries: list[dict[str, Any]]) -> int:
    """A Visitor's device progress joins the account (FR-017). Monotonic, so repeats change nothing:
    completion wins with its earliest date, the highest percent stays, the newest position stays.
    `entries` are validated; non-public lessons are left out. Returns how many were merged."""
    lessons: dict[UUID, Any] = public_lessons_by_key({entry["lesson_key"] for entry in entries})
    now = timezone.now()
    merged = 0
    with transaction.atomic():
        for entry in entries:
            lesson = lessons.get(entry["lesson_key"])
            if lesson is None:
                continue
            facts = lesson_facts(lesson)
            touched: datetime = min(entry["touched_at"], now)
            position, reported = measured(facts, entry["position"], entry["percent"])
            threshold = AUTO_COMPLETE_AT[facts["kind"]]
            completed = entry.get("completed_at")
            if completed is not None:
                completed = min(completed, now)
            elif threshold is not None and reported >= threshold:
                completed = touched

            existed = LessonProgress.objects.filter(user=user, lesson_id=facts["pk"]).exists()
            row = _locked_row(user, facts["pk"])
            if not existed or touched > row.last_touched_at:
                row.position = position
                row.last_touched_at = touched
            row.percent = max(row.percent, reported)
            if completed is not None:
                row.completed_at = min(row.completed_at or completed, completed)
            row.save()
            merged += 1
    return merged


def mark_complete(user: User, facts: dict[str, Any]) -> LessonProgress:
    """Mark complete: idempotent, and the first completion date stays (FR-009)."""
    now = timezone.now()
    with transaction.atomic():
        row = _locked_row(user, facts["pk"])
        row.completed_at = row.completed_at or now
        row.last_touched_at = now
        row.save()
    return row


def undo_complete(user: User, facts: dict[str, Any]) -> LessonProgress:
    """Undo: back to not complete, percent 0, so the old value can't complete it again (FR-004)."""
    with transaction.atomic():
        row = _locked_row(user, facts["pk"])
        row.completed_at = None
        row.percent = 0
        row.last_touched_at = timezone.now()
        row.save()
    return row
