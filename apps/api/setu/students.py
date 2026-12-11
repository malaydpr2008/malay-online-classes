"""Students of an institute: the rules (slice 025 US3, US4)."""

from __future__ import annotations

import re
from collections.abc import Mapping
from datetime import timedelta
from typing import Any

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone

from accounts.models import User

from . import form, notify
from .courses import taken
from .models import (
    Batch,
    Course,
    Institute,
    Record,
    Series,
    Student,
    StudentAccess,
    StudentLog,
)
from .numbers import next_number
from .services import Refused, _locked, _note

Action = StudentLog.Action
LOOK_AGAIN = timedelta(hours=1)  # one line per person, student and hour


def log(student: Student, action: str, by: User | None, **detail: Any) -> None:
    StudentLog.objects.create(
        institute=student.institute, student=student, action=action, by=by, detail=detail
    )


def looked_at(student: Student, by: User) -> None:
    since = timezone.now() - LOOK_AGAIN
    seen = StudentLog.objects.of(student.institute).filter(
        student=student, by=by, action=Action.OPENED, created_at__gt=since
    )
    if not seen.exists():
        log(student, Action.OPENED, by)


def _digits(text: str) -> str:
    return re.sub(r"\D", "", text)


def search_text(student: Student) -> str:
    phones = [student.phone, *(v for k, v in student.details.items() if k.endswith("_phone"))]
    parents = [v for k, v in student.details.items() if re.fullmatch(r"parent\d_name", k)]
    words = [student.name, student.number, *parents, *(_digits(phone) for phone in phones)]
    return "\n".join(words).casefold()


def find(institute: Institute, text: str) -> QuerySet[Student]:
    """By name (also a parent's), number, or phone with or without +91 and spaces."""
    rows: QuerySet[Student] = Student.objects.of(institute)
    wanted = " ".join(text.split()).casefold()
    if not wanted:
        return rows
    digits = _digits(wanted)
    # `2027-0001` is a student's number; everything else made of digits is a phone
    if len(digits) >= 4 and re.fullmatch(r"[\d\s+()./-]+", wanted) and "-" not in wanted[4:5]:
        return rows.filter(search__contains=digits[-10:])
    for word in wanted.split(" "):
        rows = rows.filter(search__contains=word)
    return rows


def open_batch(institute: Institute, pk: int, course: Course, *, full_ok: bool) -> Batch:
    """The batch somebody is put into. Call inside the institute's lock: seats are counted here."""
    batch = Batch.objects.of(institute).filter(pk=pk, course=course).first()
    if batch is None or batch.closed:
        raise Refused("batch_gone")
    if not full_ok and taken(institute).get(batch.pk, 0) >= batch.seats:
        raise Refused("batch_full")
    return batch


def course_of(institute: Institute, pk: Any) -> Course:
    course = Course.objects.of(institute).filter(pk=pk or 0).first()
    if course is None:
        raise Refused("course_gone")
    return course


def make(
    institute: Institute,
    by: User,
    columns: Mapping[str, Any],
    course: Course,
    batch: Batch | None,
    language: str,
) -> Student:
    """Inside the institute's lock."""
    student = Student(
        institute=institute,
        number=next_number(institute, Series.Kind.STUDENT),
        course=course,
        batch=batch,
        language=language,
        **columns,
    )
    student.search = search_text(student)
    student.save()
    log(student, Action.ADDED, by)
    return student


@transaction.atomic
def add(
    institute: Institute,
    by: User,
    answers: form.Answers,
    *,
    course: int,
    batch: int | None,
    full_ok: bool = False,
    language: str = "hi",
) -> Student:
    """At the counter: the front desk fills in the form with the family."""
    institute = _locked(institute)
    chosen = course_of(institute, course)
    seat = open_batch(institute, batch, chosen, full_ok=full_ok) if batch else None
    return make(institute, by, answers.columns(), chosen, seat, language)


def _again(student: Student) -> Student:
    """The student as they are now, inside the institute's lock."""
    institute = _locked(student.institute)
    row = Student.objects.of(institute).filter(pk=student.pk).first()
    if row is None:
        raise Refused("student_gone")
    row.institute = institute
    return row


@transaction.atomic
def change(student: Student, by: User, answers: form.Answers) -> Student:
    """The form's answers. The agreement stays the one that was given, unless a new one came."""
    student = _again(student)
    columns = answers.columns()
    # what the institute doesn't ask any more isn't in the form, and isn't lost either
    asked = {item.key for part in form.parts_for(student.institute) for item in part.items}
    kept = {key: value for key, value in student.details.items() if key not in asked}
    columns["details"] = {**kept, **answers.details}
    if student.agreed_at is not None and not answers.agreed["agreed_at"]:
        columns = {key: value for key, value in columns.items() if key not in form.NOT_AGREED}
    changed = [key for key in form.COLUMNS if getattr(student, key) != columns[key]]
    now = columns["details"]
    keys = set(student.details) | set(now)
    changed += sorted(key for key in keys if student.details.get(key) != now.get(key))
    for key, value in columns.items():
        setattr(student, key, value)
    student.search = search_text(student)
    student.save()
    if changed:
        log(student, Action.CHANGED, by, fields=changed)
    return student


@transaction.atomic
def move(
    student: Student, by: User, *, course: int, batch: int | None, full_ok: bool = False
) -> Student:
    """Into another course or batch, or out of the batch."""
    student = _again(student)
    institute = student.institute
    chosen = course_of(institute, course)
    if batch == student.batch_id and chosen.pk == student.course_id:
        return student
    if batch is not None and batch != student.batch_id:
        student.batch = open_batch(institute, batch, chosen, full_ok=full_ok)
    elif batch is None:
        student.batch = None
    elif chosen.pk != student.course_id:
        raise Refused("batch_gone")  # the old batch belongs to the old course
    student.course = chosen
    student.save()
    name = student.batch.name if student.batch else ""
    log(student, Action.BATCH, by, course=chosen.name, batch=name)
    notify.batch(student)
    return student


@transaction.atomic
def set_left(student: Student, by: User, left: bool) -> Student:
    """Their seat becomes free; the record stays. Coming back needs a batch again."""
    student = _again(student)
    status = Student.Status.LEFT if left else Student.Status.ACTIVE
    if student.status != status:
        student.status = status
        student.batch = None
        student.save()
        log(student, Action.LEFT if left else Action.BACK, by)
    return student


@transaction.atomic
def delete(student: Student, by: User, reason: str) -> None:
    """A record made by mistake. The number isn't given out again (FR-007)."""
    if not reason:
        raise Refused("reason_missing")
    student = _again(student)
    _note(
        student.institute, Record.Action.STUDENT_DELETED, by, number=student.number, reason=reason
    )
    student.delete()


# ── Accounts that see a student ──────────────────────────────────────────────────────────────


def connect(student: Student, user: User, relation: str) -> StudentAccess:
    """Inside the institute's lock."""
    of_student = StudentAccess.objects.of(student.institute).filter(student=student)
    own = of_student.filter(user=user).first()
    if own is not None:
        return own
    if relation == "self" and of_student.filter(relation="self").exists():
        raise Refused("self_taken")
    access = StudentAccess.objects.create(
        institute=student.institute, student=student, user=user, relation=relation
    )
    log(student, Action.CONNECTED, user, relation=relation)
    return access


@transaction.atomic
def disconnect(access: StudentAccess, by: User) -> None:
    log(access.student, Action.DISCONNECTED, by, relation=access.relation)
    access.delete()
