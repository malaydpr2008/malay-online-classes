"""Attendance of a batch: the rules (slice 026 US3, US4; research R5, R6).

One mark per student, batch and day, present or absent. Saving a day replaces its marks and writes
one line of its history. A teacher may change a day until the end of the next one; the desk later.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from django.db import transaction
from django.utils import timezone

from accounts.models import User

from .form import today
from .models import Batch, ClassDay, ClassDayLog, Institute, Mark, Person, Role, Student
from .services import Refused, _locked

DESK = {Role.HEAD.value, Role.FRONT_DESK.value}
TEACHER_DAYS = 1  # a teacher may still change yesterday


def is_desk(person: Person) -> bool:
    return bool(DESK & set(person.roles))


def batches_for(institute: Institute, person: Person) -> Any:
    """The batches a person may mark: all for the desk, their own for a teacher."""
    rows = Batch.objects.of(institute).select_related("course")
    return rows if is_desk(person) else rows.filter(teacher=person)


def closed_for(person: Person, day: date) -> bool:
    return not is_desk(person) and day < today() - timedelta(days=TEACHER_DAYS)


@dataclass
class Line:
    student: Student
    present: bool | None  # None: not marked that day


@dataclass
class Day:
    batch: Batch
    day: date
    saved: ClassDay | None
    lines: list[Line] = field(default_factory=list)


def _now_in(batch: Batch) -> list[Student]:
    return list(
        Student.objects.of(batch.institute)
        .filter(batch=batch, status=Student.Status.ACTIVE)
        .order_by("name", "pk")
    )


def day_of(batch: Batch, day: date) -> Day:
    """Who is on a day's list (research R5): those marked then, and those in the batch now."""
    saved = ClassDay.objects.of(batch.institute).filter(batch=batch, day=day).first()
    if saved is None:
        return Day(batch, day, None, [Line(student, None) for student in _now_in(batch)])
    marks = (
        Mark.objects.of(batch.institute)
        .filter(class_day=saved)
        .select_related("student")
        .order_by("student__name", "student__pk")
    )
    lines = [Line(mark.student, mark.present) for mark in marks]
    marked = {line.student.pk for line in lines}
    lines += [Line(student, None) for student in _now_in(batch) if student.pk not in marked]
    return Day(batch, day, saved, lines)


@transaction.atomic
def save_day(batch: Batch, day: date, person: Person, absent: Iterable[int]) -> Day:
    """Everybody on the list is present but those in `absent` (student ids)."""
    institute = _locked(batch.institute)
    batch.institute = institute
    if day > today():
        raise Refused("future")
    if closed_for(person, day):
        raise Refused("day_closed")
    before = day_of(batch, day)
    listed = {line.student.pk: line for line in before.lines}
    away = set(absent)
    if not listed:
        raise Refused("empty")
    if not away <= set(listed):
        raise Refused("not_in_batch")
    user: User = person.user
    saved = before.saved
    if saved is None:
        saved = ClassDay.objects.create(institute=institute, batch=batch, day=day, saved_by=user)
    else:
        saved.saved_by, saved.saved_at = user, timezone.now()
        saved.save(update_fields=["saved_by", "saved_at"])
    changed = [
        line.student.number
        for pk, line in listed.items()
        if line.present is not None and line.present != (pk not in away)
    ]
    Mark.objects.of(institute).filter(class_day=saved).delete()
    Mark.objects.of(institute).bulk_create(
        Mark(institute=institute, class_day=saved, student=line.student, present=pk not in away)
        for pk, line in listed.items()
    )
    ClassDayLog.objects.create(
        institute=institute, class_day=saved, by=user, absent=len(away), changed=sorted(changed)
    )
    return day_of(batch, day)


# ── Today, months, families ──────────────────────────────────────────────────────────────────


@dataclass
class TodayRow:
    batch: Batch
    students: int
    marked: bool
    absent: int


def today_for(institute: Institute, person: Person) -> list[TodayRow]:
    """The batches with class today (research R6)."""
    now = today()
    rows = batches_for(institute, person).filter(closed=False, days__contains=[now.isoweekday()])
    found = []
    for batch in rows.order_by("starts", "name"):
        batch.institute = institute
        day = day_of(batch, now)
        absent = sum(1 for line in day.lines if line.present is False)
        found.append(TodayRow(batch, len(day.lines), day.saved is not None, absent))
    return found


def month_bounds(year: int, month: int) -> tuple[date, date]:
    first = date(year, month, 1)
    after = date(year + (month == 12), month % 12 + 1, 1)
    return first, after - timedelta(days=1)


@dataclass
class Sheet:
    batch: Batch
    days: list[date]
    rows: list[tuple[Student, list[bool | None], int]]  # student, a mark per day, days present


def month_of(batch: Batch, year: int, month: int) -> Sheet:
    first, last = month_bounds(year, month)
    saved = list(
        ClassDay.objects.of(batch.institute)
        .filter(batch=batch, day__range=(first, last))
        .order_by("day")
    )
    marks = Mark.objects.of(batch.institute).filter(class_day__in=saved).select_related("student")
    by_student: dict[int, dict[int, bool]] = {}
    students: dict[int, Student] = {}
    for mark in marks:
        by_student.setdefault(mark.student_id, {})[mark.class_day_id] = mark.present
        students[mark.student_id] = mark.student
    for student in _now_in(batch):
        students.setdefault(student.pk, student)
    rows = []
    for student in sorted(students.values(), key=lambda one: (one.name, one.pk)):
        own = by_student.get(student.pk, {})
        cells = [own.get(day.pk) for day in saved]
        rows.append((student, cells, sum(1 for cell in cells if cell)))
    return Sheet(batch, [day.day for day in saved], rows)


def of_student(student: Student, months: int = 2) -> list[dict[str, Any]]:
    """For the student and the parents (FR-010): this month and the last one."""
    now = today()
    found = []
    year, month = now.year, now.month
    for _ in range(months):
        first, last = month_bounds(year, month)
        marks = (
            Mark.objects.of(student.institute)
            .filter(student=student, class_day__day__range=(first, last))
            .select_related("class_day")
            .order_by("class_day__day")
        )
        rows = list(marks)
        found.append(
            {
                "month": f"{year}-{month:02}",
                "marked": len(rows),
                "present": sum(1 for mark in rows if mark.present),
                "absent_days": [mark.class_day.day for mark in rows if not mark.present],
            }
        )
        year, month = (year, month - 1) if month > 1 else (year - 1, 12)
    return found
