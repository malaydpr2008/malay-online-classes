"""The audit trail in the workspace (US5): two existing sources, newest first, read-only.

`AuthEvent` (sign-ins, two-factor, roles, look-ups, downloads) and auditlog's `LogEntry` for the
models already registered (comments, question suggestions, donation reports, users). Rows are
labelled by kind and record number only: never the object's own text (research R7).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from auditlog.models import LogEntry
from django.contrib.contenttypes.models import ContentType

from accounts.models import AuthEvent

PAGE = 50
Event = AuthEvent.Event

# kind → (label, source, filter value)
STAFF_EVENTS = {
    "sign_in": ("Staff sign-ins", [Event.LOGIN_SUCCEEDED, Event.LOGIN_FAILED, Event.LOGOUT]),
    "two_factor": (
        "Two-factor",
        [Event.MFA_ENABLED, Event.MFA_FAILED, Event.MFA_RESET_BY_ADMIN],
    ),
    "roles": ("Role changes", [Event.ROLE_GRANTED, Event.ROLE_REVOKED]),
    "lookups": ("Learner look-ups and downloads", [Event.LEARNER_VIEWED, Event.REPORT_EXPORTED]),
}
CHANGES = {
    "comments": ("Comment decisions", ("engagement", "comment")),
    "questions": ("Suggested question decisions", ("qa", "questionsuggestion")),
    "donations": ("Donation report decisions", ("donations", "donationintent")),
    "users": ("User changes", ("accounts", "user")),
}
KINDS = [(key, label) for key, (label, _) in {**STAFF_EVENTS, **CHANGES}.items()]
ACTIONS = {
    LogEntry.Action.CREATE: "created",
    LogEntry.Action.UPDATE: "changed",
    LogEntry.Action.DELETE: "deleted",
}
EVENT_WORDS = {
    Event.LOGIN_SUCCEEDED: "Signed in",
    Event.LOGIN_FAILED: "Sign-in failed",
    Event.LOGOUT: "Signed out",
    Event.MFA_ENABLED: "Two-factor sign-in turned on",
    Event.MFA_FAILED: "Two-factor code refused",
    Event.MFA_RESET_BY_ADMIN: "Two-factor sign-in reset by an Admin",
    Event.ROLE_GRANTED: "Role granted",
    Event.ROLE_REVOKED: "Role removed",
    Event.LEARNER_VIEWED: "Learner looked up",
    Event.REPORT_EXPORTED: "Report downloaded",
}
# Sign-ins are shown for staff only: a Learner's sign-in history is theirs (it is in their export)
STAFF_ONLY = {Event.LOGIN_SUCCEEDED, Event.LOGIN_FAILED, Event.LOGOUT, Event.MFA_FAILED}


@dataclass(frozen=True)
class Row:
    when: datetime
    actor: str
    what: str
    subject: str
    detail: str


def _events(kind: str, actor_id: int | None, start: Any, end: Any, before: Any) -> Any:
    wanted = (
        STAFF_EVENTS[kind][1]
        if kind in STAFF_EVENTS
        else [event for _, events in STAFF_EVENTS.values() for event in events]
    )
    rows = AuthEvent.objects.filter(event__in=wanted).select_related("actor", "target")
    rows = rows.exclude(event__in=STAFF_ONLY, actor__is_staff=False).exclude(
        event__in=STAFF_ONLY, actor__isnull=True
    )
    if actor_id:
        rows = rows.filter(actor_id=actor_id)
    if start:
        rows = rows.filter(created_at__gte=start)
    if end:
        rows = rows.filter(created_at__lt=end)
    if before:
        rows = rows.filter(created_at__lt=before)
    return rows.order_by("-created_at")[: PAGE + 1]


def _changes(kind: str, actor_id: int | None, start: Any, end: Any, before: Any) -> Any:
    models = [CHANGES[kind][1]] if kind in CHANGES else [pair for _, pair in CHANGES.values()]
    types = [
        content_type.pk
        for app_label, model in models
        if (content_type := ContentType.objects.filter(app_label=app_label, model=model).first())
    ]
    rows = LogEntry.objects.filter(content_type_id__in=types).select_related(
        "actor", "content_type"
    )
    if actor_id:
        rows = rows.filter(actor_id=actor_id)
    if start:
        rows = rows.filter(timestamp__gte=start)
    if end:
        rows = rows.filter(timestamp__lt=end)
    if before:
        rows = rows.filter(timestamp__lt=before)
    return rows.order_by("-timestamp")[: PAGE + 1]


def _detail(event: AuthEvent) -> str:
    detail = event.detail or {}
    parts = [f"{key}: {detail[key]}" for key in ("role", "report", "period") if detail.get(key)]
    return ", ".join(parts)


def _changed_fields(entry: LogEntry) -> str:
    changes = entry.changes_dict if hasattr(entry, "changes_dict") else {}
    return ", ".join(sorted(changes)) if isinstance(changes, dict) else ""


def rows(
    kind: str = "",
    actor_id: int | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
    before: datetime | None = None,
) -> tuple[list[Row], datetime | None]:
    """One page, newest first, and the `before` value of the next page (None on the last)."""
    found: list[Row] = []
    if not kind or kind in STAFF_EVENTS:
        for event in _events(kind, actor_id, start, end, before):
            target = event.target.email if event.target else ""
            found.append(
                Row(
                    when=event.created_at,
                    actor=event.actor_label or "—",
                    what=EVENT_WORDS.get(event.event, event.event),
                    subject=target if target != event.actor_label else "",
                    detail=_detail(event),
                )
            )
    if not kind or kind in CHANGES:
        for entry in _changes(kind, actor_id, start, end, before):
            name = entry.content_type.name if entry.content_type else "record"
            found.append(
                Row(
                    when=entry.timestamp,
                    actor=entry.actor.email if entry.actor else "System",
                    what=f"{name.capitalize()} {ACTIONS.get(entry.action, 'changed')}",
                    subject=f"{name} #{entry.object_pk}",
                    detail=_changed_fields(entry),
                )
            )
    found.sort(key=lambda row: row.when, reverse=True)
    page = found[:PAGE]
    more = len(found) > PAGE
    return page, (page[-1].when if more and page else None)
