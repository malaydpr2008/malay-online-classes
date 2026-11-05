"""Reading discussions (FR-006, FR-010, FR-011, research R12). Comments are built here as
allow-listed dicts: full names, email, avatars, flagged words and report details can't leak."""

from __future__ import annotations

import base64
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from django.db.models import Count, Exists, F, OuterRef, Q, QuerySet, Window
from django.db.models.functions import RowNumber

from courses.models import CourseInstructor

from .models import Comment, Report
from .names import short_name
from .services import EDIT_WINDOW, can_edit
from .targets import Target

MODERATE = "engagement.moderate_comment"
PAGE_SIZE = 20
REPLY_PREVIEW = 3
THREAD_REPLY_LIMIT = 200
PUBLIC = Q(state=Comment.State.VISIBLE, author__is_active=True)


@dataclass
class Context:
    """What one viewer needs to see one discussion."""

    viewer: Any
    instructors: dict[int, str] = field(default_factory=dict)
    reported: set[int] = field(default_factory=set)
    can_moderate: bool = False

    @property
    def viewer_id(self) -> int | None:
        return self.viewer.pk if self.viewer.is_authenticated else None


def visible_count(target: Target) -> int:
    return Comment.objects.filter(PUBLIC, **target.filter).count()


def instructors_of(course: Any) -> dict[int, str]:
    """user id → the instructor's public name, read at request time so badges follow the course."""
    if course is None:
        return {}
    links = CourseInstructor.objects.filter(
        page=course, instructor__user__isnull=False
    ).select_related("instructor")
    return {link.instructor.user_id: link.instructor.name for link in links}


def context_for(viewer: Any, target: Target) -> Context:
    ctx = Context(viewer=viewer, instructors=instructors_of(target.course))
    if ctx.viewer_id is not None:
        ctx.can_moderate = ctx.viewer_id in ctx.instructors or viewer.has_perm(MODERATE)
        ctx.reported = set(
            Report.objects.filter(
                reporter=viewer,
                comment__content_type_id=target.content_type_id,
                comment__object_id=target.object_id,
            ).values_list("comment_id", flat=True)
        )
    return ctx


def _readable(viewer_id: int | None) -> Q:
    """A reply: public, or the viewer's own awaiting review or removed."""
    if viewer_id is None:
        return PUBLIC
    own = Q(author_id=viewer_id, state__in=[Comment.State.HELD, Comment.State.HIDDEN])
    return PUBLIC | own


def _top_level(target: Target, viewer_id: int | None) -> QuerySet[Comment]:
    """Top-level comments for a viewer. Anything else appears only as a placeholder, and only while
    a public reply needs it."""
    public_reply = Comment.objects.filter(PUBLIC, parent=OuterRef("pk"))
    return (
        Comment.objects.filter(parent__isnull=True, **target.filter)
        .annotate(has_public_reply=Exists(public_reply))
        .filter(_readable(viewer_id) | Q(has_public_reply=True))
        .select_related("author")
    )


def _encode(comment: Comment) -> str:
    raw = f"{comment.created_at.isoformat()}|{comment.pk}"
    return base64.urlsafe_b64encode(raw.encode()).decode()


def _decode(cursor: str | None) -> tuple[datetime, int] | None:
    if not cursor:
        return None
    try:
        when, pk = base64.urlsafe_b64decode(cursor.encode()).decode().split("|")
        return datetime.fromisoformat(when), int(pk)
    except (ValueError, UnicodeDecodeError):
        return None


def _status(comment: Comment, ctx: Context) -> str:
    mine = comment.author_id is not None and comment.author_id == ctx.viewer_id
    if comment.state == Comment.State.DELETED:
        return "placeholder_deleted"
    if comment.state in (Comment.State.HELD, Comment.State.HIDDEN):
        return str(comment.state) if mine else "placeholder_removed"
    if comment.author is None or not comment.author.is_active:
        return "placeholder_deleted"
    return "visible"


def _author(comment: Comment, ctx: Context) -> dict[str, Any]:
    assert comment.author is not None  # placeholders never reach this  # noqa: S101
    instructor = ctx.instructors.get(comment.author_id or 0)
    return {
        "name": instructor or short_name(comment.author.full_name),
        "is_instructor": instructor is not None,
    }


def payload(
    comment: Comment, ctx: Context, replies: list[Comment], reply_count: int
) -> dict[str, Any]:
    status = _status(comment, ctx)
    placeholder = status.startswith("placeholder")
    mine = comment.author_id is not None and comment.author_id == ctx.viewer_id
    editable = mine and not placeholder and can_edit(comment)
    return {
        "id": comment.pk,
        "parent": comment.parent_id,
        "status": status,
        "text": None if placeholder else comment.text,
        "author": None if placeholder else _author(comment, ctx),
        "created_at": comment.created_at,
        "edited": comment.edited_at is not None and not placeholder,
        "is_pinned": comment.is_pinned,
        "is_instructor_answer": comment.is_instructor_answer and not placeholder,
        "reply_count": reply_count,
        "replies": [payload(reply, ctx, [], 0) for reply in replies],
        "viewer": {
            "mine": mine and not placeholder,
            "can_edit": editable,
            "editable_until": comment.created_at + EDIT_WINDOW if editable else None,
            "can_delete": mine and not placeholder,
            "can_report": (ctx.viewer_id is not None and not mine and status == "visible"),
            "reported": comment.pk in ctx.reported,
            "can_moderate": ctx.can_moderate and status == "visible",
        },
    }


def _attach(comments: list[Comment], ctx: Context) -> list[dict[str, Any]]:
    """The 3 earliest readable replies and a total per comment, in two queries (research R12)."""
    ids = [comment.pk for comment in comments]
    if not ids:
        return []
    replies = (
        Comment.objects.filter(_readable(ctx.viewer_id), parent_id__in=ids)
        .annotate(
            position=Window(
                RowNumber(), partition_by=[F("parent_id")], order_by=["created_at", "id"]
            )
        )
        .filter(position__lte=REPLY_PREVIEW)
        .select_related("author")
        .order_by("parent_id", "position")
    )
    grouped: dict[int, list[Comment]] = {}
    for reply in replies:
        grouped.setdefault(reply.parent_id or 0, []).append(reply)
    totals = dict(
        Comment.objects.filter(_readable(ctx.viewer_id), parent_id__in=ids)
        .values_list("parent_id")
        .annotate(total=Count("id"))
    )
    return [
        payload(comment, ctx, grouped.get(comment.pk, []), totals.get(comment.pk, 0))
        for comment in comments
    ]


def discussion(target: Target, ctx: Context, cursor: str | None) -> dict[str, Any]:
    """A page of top-level comments, newest first. New posts can't shift later pages (keyset)."""
    position = _decode(cursor)
    base = _top_level(target, ctx.viewer_id)
    rows = base.filter(is_pinned=False)
    if position is not None:
        when, pk = position
        rows = rows.filter(Q(created_at__lt=when) | Q(created_at=when, pk__lt=pk))
    page = list(rows.order_by("-created_at", "-id")[: PAGE_SIZE + 1])
    more = len(page) > PAGE_SIZE
    page = page[:PAGE_SIZE]
    pinned = None if position is not None else base.filter(is_pinned=True).first()
    items = _attach(([pinned] if pinned else []) + page, ctx)
    return {
        "next": _encode(page[-1]) if more else None,
        "pinned": items[0] if pinned else None,
        "results": items[1:] if pinned else items,
    }


def replies_page(parent: Comment, ctx: Context, cursor: str | None) -> dict[str, Any]:
    position = _decode(cursor)
    rows = Comment.objects.filter(_readable(ctx.viewer_id), parent=parent).select_related("author")
    if position is not None:
        when, pk = position
        rows = rows.filter(Q(created_at__gt=when) | Q(created_at=when, pk__gt=pk))
    page = list(rows.order_by("created_at", "id")[: PAGE_SIZE + 1])
    more = len(page) > PAGE_SIZE
    page = page[:PAGE_SIZE]
    return {
        "next": _encode(page[-1]) if more else None,
        "results": [payload(reply, ctx, [], 0) for reply in page],
    }


def thread(comment: Comment, target: Target, ctx: Context) -> dict[str, Any] | None:
    """The whole thread around one comment, for a link to it; None if the viewer can't see it."""
    readable = _readable(ctx.viewer_id)
    if (
        comment.parent_id is not None
        and not Comment.objects.filter(readable, pk=comment.pk).exists()
    ):
        return None
    root_id = comment.parent_id or comment.pk
    root = _top_level(target, ctx.viewer_id).filter(pk=root_id).first()
    if root is None:
        return None
    replies = list(
        Comment.objects.filter(readable, parent=root)
        .select_related("author")
        .order_by("created_at", "id")[:THREAD_REPLY_LIMIT]
    )
    return payload(root, ctx, replies, len(replies))


# --- The moderation queue (research R7): derived, so items can't get out of step with comments.
_OPEN_REPORT = Exists(Report.objects.filter(comment=OuterRef("pk"), closed_at__isnull=True))


def open_items(rows: QuerySet[Any]) -> QuerySet[Any]:
    return rows.filter(
        Q(state=Comment.State.HELD) | (Q(state=Comment.State.VISIBLE) & _OPEN_REPORT)
    )


def reviewable(rows: QuerySet[Any]) -> QuerySet[Any]:
    """Everything the admin screen can show: open items, and hidden comments it can restore."""
    return rows.filter(
        Q(state__in=[Comment.State.HELD, Comment.State.HIDDEN])
        | (Q(state=Comment.State.VISIBLE) & _OPEN_REPORT)
    )


def queue_reason(rows: QuerySet[Any], reason: str) -> QuerySet[Any]:
    if reason == "hidden":
        return rows.filter(state=Comment.State.HIDDEN)
    if reason == "reported":
        return rows.filter(_OPEN_REPORT)
    return rows.filter(state=Comment.State.HELD, held_reason=reason)


def queue() -> QuerySet[Comment]:
    return open_items(Comment.objects.all()).order_by("created_at")


def queue_count() -> int:
    return open_items(Comment.objects.all()).count()
