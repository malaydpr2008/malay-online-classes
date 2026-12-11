"""Numbers that count up per institute and year, without gaps and never twice (research R5)."""

from __future__ import annotations

from .form import today
from .models import Institute, Series


def next_number(institute: Institute, kind: str) -> str:
    """Inside a transaction: the row is locked until it ends, and a rollback gives it back."""
    year = today().year
    Series.objects.of(institute).bulk_create(
        [Series(institute=institute, kind=kind, year=year)], ignore_conflicts=True
    )
    row = Series.objects.of(institute).select_for_update().get(kind=kind, year=year)
    row.last += 1
    row.save(update_fields=["last"])
    return f"{year}-{row.last:04}"
