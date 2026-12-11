"""Papers: checked, and photos drawn again without their hidden data (024 R6, 025 R9).

Of an application (`keep`), and of a student (`add`, `remove`).
"""

from __future__ import annotations

import io

from django.core.files.uploadedfile import UploadedFile
from django.db import transaction
from PIL import Image, ImageOps, UnidentifiedImageError

from accounts.models import User

from . import students
from .models import Institute, Paper, Student, StudentLog, StudentPaper
from .services import Refused, _locked

MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 60_000_000  # a phone's 50 megapixels fit
LONGEST_SIDE = 2000
PHOTO_SIDE = 800  # of a student; a paper has to be readable
PAPER_SIDE = 1600
PDF_MAX = 2 * 1024 * 1024
MAX_PAPERS = 5  # per student, the photo not counted
PHOTO_FORMATS = {"JPEG", "PNG", "WEBP"}


class BadPaper(ValueError):
    """`str()` is the code the website has words for."""


def read(
    upload: UploadedFile, *, longest: int = LONGEST_SIDE, pdf_max: int = MAX_BYTES
) -> tuple[bytes, str]:
    """(content, kind) as it is stored."""
    if (upload.size or 0) > MAX_BYTES:
        raise BadPaper("too_large")
    start = upload.read(5)
    upload.seek(0)
    if start == b"%PDF-":
        if not pdf_max:
            raise BadPaper("not_readable")
        if (upload.size or 0) > pdf_max:
            raise BadPaper("too_large")
        return upload.read(), Paper.Kind.PDF
    try:
        photo: Image.Image = Image.open(upload)
        if photo.format not in PHOTO_FORMATS or photo.width * photo.height > MAX_PIXELS:
            raise BadPaper("not_readable")
        photo = ImageOps.exif_transpose(photo).convert("RGB")
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError) as error:
        raise BadPaper("not_readable") from error
    photo.thumbnail((longest, longest))
    out = io.BytesIO()
    photo.save(out, "JPEG", quality=85)  # a new file: no place, time or camera in it
    return out.getvalue(), Paper.Kind.PHOTO


def keep(institute: Institute, paper: tuple[bytes, str]) -> None:
    Paper.objects.of(institute).delete()
    Paper.objects.create(institute=institute, content=paper[0], kind=paper[1])


# ── Of a student (slice 025) ─────────────────────────────────────────────────────────────────


@transaction.atomic
def add(student: Student, by: User, kind: str, name: str, upload: UploadedFile) -> StudentPaper:
    """A new photo takes the place of the one before."""
    is_photo = kind == StudentPaper.Kind.PHOTO
    content, found = read(
        upload, longest=PHOTO_SIDE if is_photo else PAPER_SIDE, pdf_max=0 if is_photo else PDF_MAX
    )
    institute = _locked(student.institute)
    if not Student.objects.of(institute).filter(pk=student.pk).exists():
        raise Refused("student_gone")
    same = StudentPaper.objects.of(institute).filter(student=student, kind=kind)
    if is_photo:
        same.delete()
    elif same.count() >= MAX_PAPERS:
        raise Refused("too_many")
    row = StudentPaper.objects.create(
        institute=institute, student=student, kind=kind, name=name, content=content, type=found
    )
    students.log(student, StudentLog.Action.PAPER_ADDED, by, kind=kind)
    return row


@transaction.atomic
def remove(paper: StudentPaper, by: User) -> None:
    students.log(paper.student, StudentLog.Action.PAPER_REMOVED, by, kind=paper.kind)
    paper.delete()


def photo_of(student: Student) -> bytes | None:
    rows = StudentPaper.objects.of(student.institute).filter(student=student, kind="photo")
    row = rows.first()
    return bytes(row.content) if row else None
