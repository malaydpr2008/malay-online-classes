"""Numbers that count up per institute, kind and year, without gaps and never twice (research R5 of
slice 025; financial years: R2 of slice 026)."""

from __future__ import annotations

from datetime import date

from .form import today
from .models import Institute, Series


def _next(institute: Institute, kind: str, year: int) -> int:
    """Inside a transaction: the row is locked until it ends, and a rollback gives it back."""
    Series.objects.of(institute).bulk_create(
        [Series(institute=institute, kind=kind, year=year)], ignore_conflicts=True
    )
    row = Series.objects.of(institute).select_for_update().get(kind=kind, year=year)
    row.last += 1
    row.save(update_fields=["last"])
    return row.last


def next_number(institute: Institute, kind: str) -> str:
    """A student's: `2027-0001`, per calendar year."""
    year = today().year
    return f"{year}-{_next(institute, kind, year):04}"


def financial_year(day: date) -> int:
    """The year in which the financial year of `day` starts: 1 April to 31 March."""
    return day.year if day.month >= 4 else day.year - 1


def fy_label(year: int) -> str:
    return f"{year}-{(year + 1) % 100:02}"


def next_in_year(institute: Institute, kind: str, year: int) -> str:
    """A document's: `2027-28/0001`, per financial year."""
    return f"{fy_label(year)}/{_next(institute, kind, year):04}"
