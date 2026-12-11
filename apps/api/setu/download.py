"""Lists as files for Excel (slice 025 FR-011, slice 026 FR-011): for a head, and written down."""

from __future__ import annotations

import csv
import io
from datetime import date
from typing import Any

from accounts.models import User

from . import form
from .models import Institute, IssuedDocument, Kind, Record, Student
from .services import _note

HEADINGS: list[form.Words] = [
    ("Student number", "विद्यार्थी क्रमांक"),
    ("Status", "स्थिति"),
    ("Course", "कोर्स"),
    ("Batch", "बैच"),
    ("Student since", "कब से"),
]
STATUS: dict[str, form.Words] = {"active": ("Here now", "अभी यहाँ"), "left": ("Left", "छोड़ चुके")}


def harmless(text: str) -> str:
    """Excel would run a cell that starts like a formula."""
    return f"'{text}" if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def phone(number: str) -> str:
    """`98765 43210`: without the plus, and not read as one large number."""
    if number.startswith("+91") and len(number) == 13:
        return f"{number[3:8]} {number[8:]}"
    return number


def students_file(institute: Institute, by: User, language: str) -> bytes:
    n = 1 if language == "hi" else 0
    items = [item for part in form.PARTS for item in part.items]
    items += [
        item for part in form.parts_for(institute) if part.key == "own" for item in part.items
    ]

    def cell(student: Student, item: form.Item) -> str:
        if item.key in form.COLUMNS:
            value: Any = getattr(student, item.key)
        else:
            value = student.details.get(item.key, "")
        if isinstance(value, bool):
            return (("No", "नहीं"), ("Yes", "हाँ"))[value][n]
        if item.kind == "phone":
            return phone(str(value))
        words = dict(item.choices).get(str(value))
        return words[n] if words else str(value)

    out = io.StringIO()
    sheet = csv.writer(out)
    sheet.writerow([words[n] for words in HEADINGS] + [item.label[n] for item in items])
    rows = Student.objects.of(institute).select_related("course", "batch").order_by("number")
    for student in rows:
        line = [
            student.number,
            STATUS[student.status][n],
            student.course.name,
            student.batch.name if student.batch else "",
            student.created_at.astimezone(form.INDIA).date().isoformat(),
            *(cell(student, item) for item in items),
        ]
        sheet.writerow([harmless(text) for text in line])
    _note(institute, Record.Action.STUDENTS_DOWNLOADED, by, count=len(rows))
    return out.getvalue().encode("utf-8-sig")  # Excel reads Hindi only with this mark


# ── Receipts (slice 026 FR-011): rows only, never a total ────────────────────────────────────

RECEIPT_HEADINGS: list[form.Words] = [
    ("Number", "क्रमांक"),
    ("Date", "तारीख़"),
    ("Received from", "किससे प्राप्त"),
    ("Student number", "विद्यार्थी क्रमांक"),
    ("For", "किस लिए"),
    ("Amount (₹)", "राशि (₹)"),
    ("Paid by", "भुगतान का तरीक़ा"),
    ("Reference", "संदर्भ"),
    ("Cancelled", "रद्द"),
]
WAYS: dict[str, form.Words] = {
    "cash": ("Cash", "नकद"),
    "upi": ("UPI", "यूपीआई"),
    "cheque": ("Cheque", "चेक"),
    "bank": ("Bank transfer", "बैंक ट्रांसफ़र"),
    "other": ("Other", "अन्य"),
}


def receipts_file(
    institute: Institute, by: User, language: str, start: date | None, end: date | None
) -> bytes:
    n = 1 if language == "hi" else 0
    rows = IssuedDocument.objects.of(institute).filter(kind=Kind.RECEIPT).order_by("fy", "pk")
    out = io.StringIO()
    sheet = csv.writer(out)
    sheet.writerow([words[n] for words in RECEIPT_HEADINGS])
    count = 0
    for row in rows:
        values = row.values
        day = date.fromisoformat(values["date"])
        if (start and day < start) or (end and day > end):
            continue
        line = [
            row.number,
            values["date"],
            values.get("received_from", ""),
            values.get("student_number", ""),
            values.get("purpose", ""),
            str(values.get("rupees", "")),
            WAYS.get(values.get("way", ""), ("", ""))[n],
            values.get("reference", ""),
            row.reason if row.cancelled else "",
        ]
        sheet.writerow([harmless(text) for text in line])
        count += 1
    _note(institute, Record.Action.RECEIPTS_DOWNLOADED, by, count=count)
    return out.getvalue().encode("utf-8-sig")
