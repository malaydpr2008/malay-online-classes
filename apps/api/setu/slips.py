"""The joining slip: a code that connects one account to one student (research R7)."""

from __future__ import annotations

import re
import secrets
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac

from accounts.models import User

from . import students
from .models import JoinCode, Student, StudentAccess, StudentLog
from .services import Refused, _locked

# Nothing that can be mistaken on paper: no 0 and O, no 1 and I
ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
LENGTH = 8
LASTS = timedelta(days=30)


def _digest(code: str) -> str:
    return salted_hmac("setu.slip", code, algorithm="sha256").hexdigest()


def plain(typed: str) -> str:
    """As it is compared: people type small letters, spaces and the dash."""
    return re.sub(r"[\s-]", "", typed).upper()


def shown(code: str) -> str:
    return f"{code[:4]}-{code[4:]}"


@transaction.atomic
def make(student: Student, by: User) -> tuple[JoinCode, str]:
    """A new slip and its code, which is never stored; the slip before it stops working."""
    _locked(student.institute)
    code = "".join(secrets.choice(ALPHABET) for _ in range(LENGTH))
    JoinCode.objects.of(student.institute).filter(student=student).delete()
    row = JoinCode.objects.create(
        institute=student.institute,
        student=student,
        digest=_digest(code),
        expires_at=timezone.now() + LASTS,
        made_by=by,
    )
    students.log(student, StudentLog.Action.SLIP, by)
    return row, code


def find(typed: str) -> JoinCode | None:
    """Wrong, used, too old, or of a paused institute: always the same nothing."""
    row = JoinCode.objects.with_digest(_digest(plain(typed))).first()
    return row if row is not None and row.institute.is_open else None


@transaction.atomic
def join(typed: str, user: User, relation: str) -> StudentAccess:
    """Works once. Who sees the student already keeps the slip for somebody else."""
    found = find(typed)
    if found is None:
        raise Refused("slip_gone")
    institute = _locked(found.institute)
    row = JoinCode.objects.of(institute).filter(pk=found.pk).select_related("student").first()
    if row is None:  # somebody was quicker
        raise Refused("slip_gone")
    student = row.student
    student.institute = institute
    if StudentAccess.objects.of(institute).filter(student=student, user=user).exists():
        raise Refused("already_connected")
    access = students.connect(student, user, relation)
    row.delete()
    return access
