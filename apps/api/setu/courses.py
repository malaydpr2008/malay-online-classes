"""Courses, batches and the form of an institute: the rules (slice 025 US1, FR-001, FR-004)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from django.db import transaction
from django.db.models import Count

from accounts.models import User

from . import form
from .models import Batch, Course, FormChoices, Institute, Person, Record, Registration, Student
from .services import Refused, _locked, _note

Action = Record.Action


def taken(institute: Institute) -> dict[int, int]:
    """Batch → seats taken: its active students."""
    rows = Student.objects.of(institute).filter(status="active", batch__isnull=False)
    counted = rows.order_by().values("batch").annotate(n=Count("pk"))
    return {row["batch"]: row["n"] for row in counted}


@transaction.atomic
def save_course(
    institute: Institute, by: User, values: Mapping[str, Any], course: Course | None = None
) -> Course:
    institute = _locked(institute)
    course = course or Course(institute=institute)
    for field, value in values.items():
        setattr(course, field, value)
    others = Course.objects.of(institute).filter(name__iexact=course.name).exclude(pk=course.pk)
    if others.exists():
        raise Refused("name_taken")
    course.save()
    _note(institute, Action.COURSE_SAVED, by, name=course.name)
    return course


@transaction.atomic
def delete_course(course: Course, by: User) -> None:
    institute = _locked(course.institute)
    used = (Batch, Student, Registration)
    if any(model.objects.of(institute).filter(course=course).exists() for model in used):
        raise Refused("in_use")
    _note(institute, Action.COURSE_DELETED, by, name=course.name)
    course.delete()


@transaction.atomic
def save_batch(
    institute: Institute, by: User, values: Mapping[str, Any], batch: Batch | None = None
) -> Batch:
    """`values` holds `course` and `teacher` as numbers; both must be of this institute."""
    institute = _locked(institute)
    batch = batch or Batch(institute=institute)
    for field in ("name", "days", "starts", "ends", "room", "seats", "closed"):
        if field in values:
            setattr(batch, field, values[field])
    if "course" in values:
        course = Course.objects.of(institute).filter(pk=values["course"]).first()
        if course is None:
            raise Refused("course_gone")
        moved = batch.pk is not None and batch.course_id != course.pk
        if moved and Student.objects.of(institute).filter(batch=batch).exists():
            raise Refused("in_use")
        batch.course = course
    if "teacher" in values:
        people = Person.objects.of(institute).filter(pk=values["teacher"] or 0)
        batch.teacher = people.first()
        if values["teacher"] and batch.teacher is None:
            raise Refused("person_gone")
    if batch.ends <= batch.starts:
        raise Refused("times")
    others = Batch.objects.of(institute).filter(course=batch.course, name__iexact=batch.name)
    if others.exclude(pk=batch.pk).exists():
        raise Refused("name_taken")
    batch.save()
    _note(institute, Action.BATCH_SAVED, by, name=batch.name)
    return batch


@transaction.atomic
def delete_batch(batch: Batch, by: User) -> None:
    institute = _locked(batch.institute)
    if Student.objects.of(institute).filter(batch=batch).exists():
        raise Refused("in_use")
    _note(institute, Action.BATCH_DELETED, by, name=batch.name)
    batch.delete()


@transaction.atomic
def change_form(
    institute: Institute, by: User, hidden: list[str], questions: list[dict[str, Any]]
) -> FormChoices:
    institute = _locked(institute)
    row = form.choices_of(institute)
    row.hidden = sorted(form.CAN_HIDE & set(hidden))
    row.questions = form.clean_questions(questions)
    row.save()
    _note(institute, Action.FORM_CHANGED, by)
    return row
