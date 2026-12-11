"""From the form to a student: the rules (slice 025 US2, FR-005).

new → contact → accepted | waiting | declined, and waiting → accepted | declined.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from accounts.models import User

from . import form, notify, students
from .models import Course, Institute, Registration, Student
from .services import Refused, _locked

Status = Registration.Status
MAX_OPEN = 10  # undecided registrations of one person in one institute


def open_institute(slug: str) -> Institute | None:
    """Where somebody can register now."""
    return Institute.objects.filter(slug=slug, status=Institute.Status.APPROVED).first()


def _course_in_form(institute: Institute, pk: Any, kept: int | None = None) -> Course:
    """A course of the form; `kept`: the one already chosen may be hidden meanwhile."""
    course = students.course_of(institute, pk)
    if not course.in_form and course.pk != kept:
        raise Refused("course_gone")
    return course


@transaction.atomic
def send(
    institute: Institute,
    user: User,
    answers: form.Answers,
    *,
    course: int,
    for_self: bool,
    language: str,
) -> Registration:
    institute = _locked(institute)
    if not institute.is_open:
        raise Refused("not_open")
    chosen = _course_in_form(institute, course)
    own = Registration.objects.of(institute).filter(sent_by=user).undecided()
    if own.filter(name__iexact=answers.name, born=answers.born).exists():
        raise Refused("already_sent")
    if own.count() >= MAX_OPEN:
        raise Refused("too_many")
    row = Registration.objects.create(
        institute=institute,
        sent_by=user,
        for_self=for_self,
        course=chosen,
        language=language,
        **answers.columns(),
    )
    notify.registration(row)
    return row


def _again(row: Registration) -> Registration:
    """The registration as it is now, inside the institute's lock, if it is still undecided."""
    institute = _locked(row.institute)
    if not institute.is_open:
        raise Refused("paused")
    found = Registration.objects.of(institute).filter(pk=row.pk).first()
    if found is None:
        raise Refused("registration_gone")
    if not found.is_open:
        raise Refused("already_decided")
    found.institute = institute
    return found


@transaction.atomic
def correct(
    row: Registration, answers: form.Answers, *, course: int, for_self: bool
) -> Registration:
    """By the person who sent it, until it is decided."""
    row = _again(row)
    row.course = _course_in_form(row.institute, course, kept=row.course_id)
    row.for_self = for_self
    for key, value in answers.columns().items():
        setattr(row, key, value)
    row.save()
    return row


@transaction.atomic
def take_back(row: Registration) -> None:
    _again(row).delete()


# ── The institute decides ────────────────────────────────────────────────────────────────────


def opened(row: Registration) -> None:
    if row.opened_at is None:
        row.opened_at = timezone.now()
        row.save(update_fields=["opened_at"])


def same_child(row: Registration) -> list[str]:
    """Numbers of students who look like this one, for a note before accepting."""
    if row.born is None:
        return []
    like = Q(name__iexact=row.name) | Q(phone=row.phone)
    found = Student.objects.of(row.institute).filter(like, born=row.born)
    return [student.number for student in found[:5]]


def _decide(row: Registration, by: User, status: str, reason: str = "") -> None:
    row.status, row.reason = status, reason
    row.decided_by, row.decided_at = by, timezone.now()


@transaction.atomic
def mark(row: Registration, by: User, status: str) -> Registration:
    """`contact` or `waiting`: not decided yet."""
    row = _again(row)
    if status == Status.CONTACT and row.status != Status.NEW:
        raise Refused("already_decided")
    if row.status != status:
        row.status = status
        row.save()
        if status == Status.WAITING:
            notify.registration_state(row, "setu_reg_waiting")
    return row


@transaction.atomic
def decline(row: Registration, by: User, reason: str) -> Registration:
    if not reason:
        raise Refused("reason_missing")
    row = _again(row)
    _decide(row, by, Status.DECLINED, reason)
    row.save()
    notify.registration_state(row, "setu_reg_declined", email=True)
    return row


@transaction.atomic
def accept(
    row: Registration,
    by: User,
    *,
    course: int | None = None,
    batch: int | None = None,
    full_ok: bool = False,
) -> Student:
    """The registration becomes a student; the sender sees the student's page from now on."""
    row = _again(row)
    institute = row.institute
    chosen = students.course_of(institute, course or row.course_id)
    seat = students.open_batch(institute, batch, chosen, full_ok=full_ok) if batch else None
    columns: Mapping[str, Any] = {
        key: getattr(row, key) for key in (*form.COLUMNS, "details", *form.NOT_AGREED)
    }
    student = students.make(institute, by, columns, chosen, seat, row.language)
    if row.sent_by is not None:
        students.connect(student, row.sent_by, "self" if row.for_self else "parent")
    _decide(row, by, Status.ACCEPTED)
    row.student = student
    # the child's data exists once from now on (research R4)
    row.name, row.born, row.phone, row.details = "", None, "", {}
    row.agreed_version, row.agreed_name, row.agreed_at = "", "", None
    row.save()
    notify.registration_state(row, "setu_reg_accepted", email=True)
    return student
