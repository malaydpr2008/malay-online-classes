"""A learner's suggested questions in their export (FR-020, research R15).

Deletion needs no code: suggestions go with the account (CASCADE), and a Question's
`source_suggestion` becomes empty (SET_NULL), so its credit disappears.
"""

from __future__ import annotations

from typing import Any

from .models import QuestionSuggestion


def _iso(value: Any) -> str | None:
    return value.isoformat() if value else None


def export_section(user: Any) -> list[dict[str, Any]]:
    return [
        {
            "title": row.title,
            "details": row.details,
            "status": row.status,
            "show_my_name": row.credit_consent,
            "decline_reason": row.decline_reason or None,
            "staff_note": row.staff_note or None,
            "created_at": _iso(row.created_at),
            "updated_at": _iso(row.updated_at),
        }
        for row in QuestionSuggestion.objects.filter(user=user).order_by("created_at")
    ]
