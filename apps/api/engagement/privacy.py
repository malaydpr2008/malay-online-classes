"""A person's comments, likes and reports in their export and on deletion (FR-026, research R16).

Only `author.is_active` hides comments during the grace period; `forget` runs at the purge."""

from __future__ import annotations

from typing import Any

from .models import Comment, Like, Report
from .services import erase
from .targets import page_of


def _iso(value: Any) -> str | None:
    return value.isoformat() if value else None


def _title(row: Any) -> str:
    page = page_of(row)
    return str(page.title) if page is not None else ""


def export_section(user: Any) -> dict[str, Any]:
    return {
        "comments": [
            {
                "on": _title(row),
                "text": row.text,
                "state": row.state,
                "created_at": _iso(row.created_at),
                "edited_at": _iso(row.edited_at),
            }
            for row in Comment.objects.filter(author=user).order_by("created_at")
        ],
        "likes": [
            {"on": _title(row), "created_at": _iso(row.created_at)}
            for row in Like.objects.filter(user=user).order_by("created_at")
        ],
        "reports": [
            {
                "comment_id": row.comment_id,
                "reason": row.reason,
                "note": row.note,
                "created_at": _iso(row.created_at),
            }
            for row in Report.objects.filter(reporter=user).order_by("created_at")
        ],
    }


def forget(user: Any) -> None:
    """Likes and reports leave by cascade. Comments go, or stay as empty placeholders for others'
    replies. Tidying a parent can remove a later row in this list, so each is looked up afresh."""
    for pk in list(Comment.objects.filter(author=user).values_list("pk", flat=True)):
        comment = Comment.objects.filter(pk=pk).first()
        if comment is not None and comment.state != Comment.State.DELETED:
            erase(comment)
