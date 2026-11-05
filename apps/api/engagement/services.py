"""The rules for writing comments (FR-006 to FR-012; data-model.md's state table)."""

from __future__ import annotations

import unicodedata
from datetime import timedelta
from typing import Any

from django.db import IntegrityError, transaction
from django.utils import timezone

from cms.models import SiteSettings

from . import errors
from .models import MAX_TEXT, Comment, Report
from .profanity import find_listed
from .targets import Target

EDIT_WINDOW = timedelta(minutes=15)
DUPLICATE_WINDOW = timedelta(seconds=60)
NEW_ACCOUNT_AGE = timedelta(hours=24)
# Hindi needs the two zero-width joiners; every other invisible character is a way to fake text.
KEEP = {"\n", "‌", "‍"}
Result = tuple[Comment, bool]


def clean_text(raw: str) -> str:
    text = unicodedata.normalize("NFC", raw).replace("\r\n", "\n").replace("\r", "\n")
    text = "".join(
        char for char in text if char in KEEP or unicodedata.category(char) not in ("Cc", "Cf")
    ).strip()
    if not text or len(text) > MAX_TEXT:
        raise errors.invalid_text()
    return text


def _review(author: Any, text: str) -> dict[str, Any]:
    """Which state new text starts in (FR-016, FR-022)."""
    settings = SiteSettings.load()
    words = find_listed(text, settings.blocked_words)
    if settings.premoderate_new_accounts and author.date_joined > timezone.now() - NEW_ACCOUNT_AGE:
        reason = Comment.HeldReason.NEW_ACCOUNT
    elif words:
        reason = Comment.HeldReason.PROFANITY
    else:
        return {"state": Comment.State.VISIBLE, "held_reason": "", "flagged_words": []}
    return {"state": Comment.State.HELD, "held_reason": reason, "flagged_words": words}


def _visible_parent(parent_id: int, target: Target) -> Comment:
    """The top-level comment a reply joins: threads are never deeper than two levels (FR-007)."""
    parent = (
        Comment.objects.select_related("parent", "author")
        .filter(pk=parent_id, **target.filter)
        .first()
    )
    if parent is None:
        raise errors.parent_unavailable()
    root = parent.parent or parent
    if any(
        item.state != Comment.State.VISIBLE or not (item.author and item.author.is_active)
        for item in {parent, root}
    ):
        raise errors.parent_unavailable()
    return root


def create(author: Any, target: Target, raw_text: str, parent_id: int | None = None) -> Result:
    """Returns the comment, and whether it is new: a repeat within 60 s isn't (research R13)."""
    if not target.comments_open:
        raise errors.comments_closed()
    text = clean_text(raw_text)
    parent = _visible_parent(parent_id, target) if parent_id is not None else None
    with transaction.atomic():
        repeat = (
            Comment.objects.filter(
                author=author,
                parent=parent,
                text=text,
                created_at__gte=timezone.now() - DUPLICATE_WINDOW,
                **target.filter,
            )
            .exclude(state=Comment.State.DELETED)
            .first()
        )
        if repeat is not None:
            return repeat, False
        comment = Comment.objects.create(
            author=author, parent=parent, text=text, **target.filter, **_review(author, text)
        )
    _after_visible(comment)
    return comment, True


def can_edit(comment: Comment, now: Any = None) -> bool:
    return comment.state in (Comment.State.VISIBLE, Comment.State.HELD) and (
        (now or timezone.now()) < comment.created_at + EDIT_WINDOW
    )


def edit(author: Any, comment_id: int, raw_text: str) -> Comment:
    text = clean_text(raw_text)
    with transaction.atomic():
        comment = Comment.objects.select_for_update().get(pk=comment_id)
        if comment.author_id != author.pk:
            raise errors.forbidden()
        if not can_edit(comment):
            raise errors.edit_window_over()
        was_held = comment.state == Comment.State.HELD
        words = find_listed(text, SiteSettings.load().blocked_words)
        comment.text = text
        comment.edited_at = timezone.now()
        comment.flagged_words = words
        if words:
            if not was_held:
                comment.held_reason = Comment.HeldReason.PROFANITY
            comment.state = Comment.State.HELD
            comment.is_pinned = False
        elif comment.held_reason == Comment.HeldReason.PROFANITY:
            comment.state = Comment.State.VISIBLE
            comment.held_reason = ""
        comment.save()
    if was_held and comment.state == Comment.State.VISIBLE:
        _after_visible(comment)
    return comment


def _erase(comment: Comment) -> None:
    """Text goes at once. The row stays only while replies of any state need it (research R7)."""
    parent_id = comment.parent_id
    _close_reports(comment, None)
    if comment.replies.exists():
        comment.text = ""
        comment.state = Comment.State.DELETED
        comment.held_reason = ""
        comment.flagged_words = []
        comment.is_pinned = False
        comment.is_instructor_answer = False
        comment.save()
        return
    comment.delete()
    if parent_id is not None:
        # A deleted parent stayed only for this reply; with its last reply gone it can go too.
        Comment.objects.filter(
            pk=parent_id, state=Comment.State.DELETED, replies__isnull=True
        ).delete()


def delete(author: Any, comment_id: int) -> None:
    with transaction.atomic():
        comment = Comment.objects.select_for_update().get(pk=comment_id)
        if comment.author_id != author.pk:
            raise errors.forbidden()
        if comment.state == Comment.State.DELETED:
            return
        _erase(comment)


def _after_visible(comment: Comment) -> None:
    """Runs when a comment first becomes public (US4 sends the instructor's email from here)."""


def _close_reports(comment: Comment, actor: Any) -> None:
    comment.reports.filter(closed_at__isnull=True).update(closed_at=timezone.now(), closed_by=actor)


def report(reporter: Any, comment: Comment, reason: str, note: str = "") -> bool:
    """True if recorded. A report never changes the comment; only a moderator does."""
    if comment.author_id == reporter.pk:
        raise errors.forbidden()
    try:
        with transaction.atomic():
            _, created = Report.objects.get_or_create(
                comment=comment, reporter=reporter, defaults={"reason": reason, "note": note}
            )
    except IntegrityError:  # the same report, twice at once
        return False
    return created


def approve(comment_id: int, actor: Any) -> bool:
    """Clears a queue item, or restores a hidden comment. False if nothing is left to decide."""
    with transaction.atomic():
        comment = Comment.objects.select_for_update().filter(pk=comment_id).first()
        if comment is None or comment.state == Comment.State.DELETED:
            return False
        has_reports = comment.reports.filter(closed_at__isnull=True).exists()
        if comment.state == Comment.State.VISIBLE and not has_reports:
            return False
        was_visible = comment.state == Comment.State.VISIBLE
        comment.state = Comment.State.VISIBLE
        comment.held_reason = ""
        comment.reviewed_by = actor
        comment.reviewed_at = timezone.now()
        comment.save()
        _close_reports(comment, actor)
    if not was_visible:
        _after_visible(comment)
    return True


def hide(comment_id: int, actor: Any) -> bool:
    """False if it was already hidden or gone."""
    with transaction.atomic():
        comment = Comment.objects.select_for_update().filter(pk=comment_id).first()
        if comment is None or comment.state not in (Comment.State.VISIBLE, Comment.State.HELD):
            return False
        comment.state = Comment.State.HIDDEN
        comment.held_reason = ""
        comment.is_pinned = False
        comment.reviewed_by = actor
        comment.reviewed_at = timezone.now()
        comment.save()
        _close_reports(comment, actor)
    return True


def hide_or_raise(comment_id: int, actor: Any) -> None:
    if not hide(comment_id, actor):
        raise errors.already_handled()
