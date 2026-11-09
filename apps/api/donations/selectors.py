"""Public reads of donation reports (slice 009 research R10).

The supporters wall is the only public view, and it is built from an allow-list: a name, a message
and the month. Never the amount, an id, UTM or anything about the review.
"""

from __future__ import annotations

from typing import TypedDict
from zoneinfo import ZoneInfo

from django.db.models import QuerySet

from .models import DonationIntent

IST = ZoneInfo("Asia/Kolkata")


class WallEntry(TypedDict):
    name: str
    message: str
    month: str  # YYYY-MM, when the Admin approved it (IST)


def on_wall() -> QuerySet[DonationIntent]:
    return (
        DonationIntent.objects.filter(show_on_wall=True, wall_approved_at__isnull=False)
        .exclude(name="")
        .order_by("-wall_approved_at", "-pk")
    )


def wall(limit: int) -> list[WallEntry]:
    rows = on_wall().only("name", "message", "wall_approved_at")[:limit]
    return [
        {
            "name": row.name,
            "message": row.message,
            "month": row.wall_approved_at.astimezone(IST).strftime("%Y-%m"),
        }
        for row in rows
        if row.wall_approved_at is not None
    ]
