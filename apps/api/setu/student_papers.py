"""The photo and the papers of a student (025 R9): few, small, and kept with the student."""

from __future__ import annotations

from django.core.files.uploadedfile import UploadedFile
from django.db import transaction

from accounts.models import User

from . import papers, students
from .models import Student, StudentLog, StudentPaper
from .services import Refused, _locked

PHOTO_SIDE = 480  # of a student: sharp at passport size; a paper has to be readable
PAPER_SIDE = 1600
PDF_MAX = 2 * 1024 * 1024
MAX_PAPERS = 5  # per student, the photo not counted


@transaction.atomic
def add(student: Student, by: User, kind: str, name: str, upload: UploadedFile) -> StudentPaper:
    """A new photo takes the place of the one before."""
    is_photo = kind == StudentPaper.Kind.PHOTO
    content, found = papers.read(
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
