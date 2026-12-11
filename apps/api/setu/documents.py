"""Documents of an institute: the rules (slice 026, research R1 to R3, R9).

A document is made once, with everything it prints copied into `values`, and never changed. A head
can cancel it; its number stays used. Nothing here, or anywhere, adds amounts up (FR-005).
"""

from __future__ import annotations

import secrets
from collections.abc import Mapping
from datetime import date, timedelta
from typing import Any

from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.utils import timezone

from accounts.models import User

from . import students, words
from .form import INDIA, today
from .models import (
    DocumentSettings,
    Institute,
    IssuedDocument,
    Kind,
    Record,
    Student,
    StudentAccess,
    StudentLog,
)
from .numbers import financial_year, next_in_year
from .services import Refused, _locked, _note
from .slips import ALPHABET

CODE_LENGTH = 10  # 50 bits (research R3)
BACK = timedelta(days=30)  # a receipt may be dated this far back
PREFIX = {Kind.RECEIPT: "", Kind.ADMISSION: "AL/", Kind.STUDIES: "SL/", Kind.CARD: "ID/"}
CHECKED_FOR = 300  # seconds a check answer may be kept (research R3)


# ── Settings ─────────────────────────────────────────────────────────────────────────────────


def settings_of(institute: Institute) -> DocumentSettings:
    found = DocumentSettings.objects.of(institute).first()
    return found or DocumentSettings(institute=institute)


@transaction.atomic
def save_settings(institute: Institute, by: User, values: Mapping[str, Any]) -> DocumentSettings:
    _locked(institute)
    row = settings_of(institute)
    for name in ("signer_name", "signer_title", "receipt_note"):
        setattr(row, name, values[name].strip())
    row.kinds = [kind for kind in Kind.values if kind in set(values["kinds"])]
    row.changed_by, row.changed_at = by, timezone.now()
    row.save()
    _note(institute, Record.Action.DOCUMENTS_SET, by)
    return row


def ready_for(institute: Institute, kind: str) -> DocumentSettings:
    """The institute uses this kind and has named who signs."""
    row = settings_of(institute)
    if not row.signer_name:
        raise Refused("no_signer")
    if kind not in row.kinds:
        raise Refused("kind_off")
    return row


# ── Making and cancelling ────────────────────────────────────────────────────────────────────


def date_allowed(day: date) -> bool:
    now = today()
    return now - BACK <= day <= now


def _new_code() -> str:
    while True:
        code = "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))
        if not IssuedDocument.objects.with_code(code).exists():
            return code


def shown_code(code: str) -> str:
    return f"{code[:5]}-{code[5:]}"


def guardian_of(student: Student) -> str:
    return str(student.details.get("parent1_name", ""))


def _make(
    institute: Institute,
    by: User,
    kind: str,
    day: date,
    language: str,
    values: Mapping[str, Any],
    student: Student | None,
) -> IssuedDocument:
    """Inside the caller's transaction, after `_locked(institute)`."""
    signer = ready_for(institute, kind)
    year = financial_year(day)
    number = PREFIX[Kind(kind)] + next_in_year(institute, kind, year)
    whole = {
        "institute_name": institute.name,
        "institute_address": institute.address,
        "institute_phone": institute.phone,
        "signer_name": signer.signer_name,
        "signer_title": signer.signer_title,
        "date": day.isoformat(),
        **values,
    }
    name = str(values.get("received_from") or values.get("student_name") or "")
    for _ in range(3):  # two papers can't get the same code, however unlikely
        try:
            with transaction.atomic():
                row = IssuedDocument.objects.create(
                    institute=institute,
                    kind=kind,
                    number=number,
                    fy=year,
                    code=_new_code(),
                    language=language,
                    student=student,
                    values=whole,
                    search=f"{name} {number}".lower(),
                    made_by=by,
                )
            break
        except IntegrityError:
            continue
    else:  # pragma: no cover
        raise RuntimeError("no free check code")
    _note(institute, Record.Action.DOCUMENT_MADE, by, kind=kind, number=number)
    if student is not None:
        students.log(student, StudentLog.Action.DOCUMENT, by, kind=kind, number=number)
    return row


@transaction.atomic
def make_receipt(
    institute: Institute,
    by: User,
    *,
    received_from: str,
    purpose: str,
    rupees: int,
    way: str,
    language: str,
    reference: str = "",
    day: date | None = None,
    student: Student | None = None,
) -> IssuedDocument:
    institute = _locked(institute)
    day = day or today()
    if not date_allowed(day):
        raise Refused("receipt_date")
    if not words.LOWEST <= rupees <= words.HIGHEST:
        raise Refused("amount")
    signer = ready_for(institute, Kind.RECEIPT)
    values = {
        "received_from": received_from.strip(),
        "student_name": student.name if student else "",
        "student_number": student.number if student else "",
        "purpose": purpose.strip(),
        "rupees": rupees,
        "figures": words.in_figures(rupees),
        "words": words.in_words(rupees, language),
        "way": way,
        "reference": reference.strip(),
        "note": signer.receipt_note,
    }
    return _make(institute, by, Kind.RECEIPT, day, language, values, student)


@transaction.atomic
def cancel(row: IssuedDocument, by: User, reason: str) -> IssuedDocument:
    _locked(row.institute)
    locked = IssuedDocument.objects.of(row.institute).select_for_update().get(pk=row.pk)
    if locked.cancelled:
        raise Refused("already_cancelled")
    locked.cancelled_at, locked.cancelled_by, locked.reason = timezone.now(), by, reason.strip()
    locked.save(update_fields=["cancelled_at", "cancelled_by", "reason"])
    _note(
        row.institute,
        Record.Action.DOCUMENT_CANCELLED,
        by,
        kind=locked.kind,
        number=locked.number,
    )
    cache.delete(_check_key(locked.code))
    return locked


# ── The public check (research R3) ───────────────────────────────────────────────────────────


def _check_key(code: str) -> str:
    return f"setu:check:{code}"


def check(code: str) -> dict[str, Any] | None:
    """The five facts anybody holding the paper may read; None for every code we don't know."""
    key = _check_key(code)
    found = cache.get(key)
    if found is not None:
        return found or None
    row = IssuedDocument.objects.with_code(code).first()
    answer: dict[str, Any] = {}
    if row is not None and row.institute.was_approved:
        answer = {
            "issuer": row.institute.name,
            "kind": row.kind,
            "number": row.number,
            "date": row.values.get("date", ""),
            "valid": not row.cancelled,
            "cancelled_on": timezone.localtime(row.cancelled_at, INDIA).date().isoformat()
            if row.cancelled_at
            else None,
        }
    cache.set(key, answer, CHECKED_FOR)
    return answer or None


# ── What a family sees (FR-010) ──────────────────────────────────────────────────────────────


def of_student(student: Student) -> list[dict[str, Any]]:
    """The student's own papers that aren't cancelled; a receipt for a typed name has no student."""
    rows = IssuedDocument.objects.of(student.institute).filter(
        student=student, cancelled_at__isnull=True
    )
    return [
        {"id": row.pk, "kind": row.kind, "number": row.number, "date": row.values["date"]}
        for row in rows
    ]


def for_family(user: User, student_pk: int, pk: int) -> IssuedDocument | None:
    """A paper of a student this account may see, or None (the same 404 for everything else)."""
    access = StudentAccess.objects.held_by(user).filter(student_id=student_pk).first()
    if access is None:
        return None
    row = (
        IssuedDocument.objects.of(access.institute)
        .filter(pk=pk, student_id=student_pk, cancelled_at__isnull=True)
        .select_related("institute")
        .first()
    )
    return row
