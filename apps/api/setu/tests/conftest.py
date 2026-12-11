from __future__ import annotations

import io
import itertools
from datetime import time, timedelta
from typing import Any

import pytest
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient

from accounts import roles
from accounts.models import User
from setu import courses, form, pages, registrations, student_papers, students
from setu.models import Institute, Person
from telegram.models import TelegramAccount

HOME = "/api/v1/setu/"
APPLICATIONS = f"{HOME}applications/"
FORM = {
    "kind": "coaching",
    "name": "Ravi Coaching",
    "city": "Bhopal",
    "address": "12 Station Road",
    "phone": "98765 43210",
    "teaches": "Maths and science, classes 9 to 12",
}
_numbers = itertools.count(1)


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()  # the fake Telegram's calls and the throttles
    yield
    cache.clear()


def make(name: str = "Ravi Verma", *, telegram: bool = True, **fields: Any) -> User:
    number = next(_numbers)
    user = User.objects.create_user(
        email=f"person{number}@example.com", password="Strong-pass-2026", full_name=name, **fields
    )
    if telegram:
        TelegramAccount.objects.create(user=user, tg_user_id=800_000 + number, first_name=name)
    return user


def make_staff(name: str = "Ravi Verma", *, role: str = roles.ADMIN, **fields: Any) -> User:
    user = make(name, **fields)
    user.groups.add(Group.objects.get(name=role))
    user.refresh_from_db()
    return user


def make_owner() -> User:
    return make_staff("Malay", role=roles.SUPER_ADMIN)


def open_institute(*people: tuple[User, list[str]], name: str = "Ravi Coaching") -> Institute:
    """An approved institute with these people in it."""
    fields = {**FORM, "name": name, "phone": "+919876543210"}
    institute = Institute.objects.create(
        slug=f"institute-{next(_numbers)}", status=Institute.Status.APPROVED, **fields
    )
    for user, has in people:
        Person.objects.create(institute=institute, user=user, roles=has)
    return institute


def place(institute: Institute, user: User) -> Person:
    return Person.objects.of(institute).get(user=user)


def api(user: User, *, code: bool = True) -> APIClient:
    """Signed in; with `code` the second step of a head was done on this device."""
    client = APIClient()
    client.force_authenticate(user)
    if code:
        session = client.session
        until = timezone.now() + timedelta(days=7)
        session["setu_step"] = {"user": user.pk, "until": until.timestamp()}
        session.save()
    return client


def inside(institute: Institute, rest: str = "") -> str:
    return f"{HOME}institutes/{institute.slug}/{rest}"


def photo(size: tuple[int, int] = (3000, 2000), **save: Any) -> SimpleUploadedFile:
    out = io.BytesIO()
    Image.new("RGB", size, "#b45309").save(out, "JPEG", **save)
    return SimpleUploadedFile("board.jpg", out.getvalue(), content_type="image/jpeg")


def chat_of(user: User) -> int:
    return int(TelegramAccount.objects.get(user=user).tg_user_id)


# ── Slice 025 ────────────────────────────────────────────────────────────────────────────────

CHILD = {
    "name": "Meena Shah",
    "born": "2013-05-04",
    "phone": "98765 43210",
    "parent1_name": "Suresh Shah",
    "parent1_relation": "father",
    "parent1_phone": "91234 56789",
    "city": "Dungarpur",
}


def answers(institute: Institute, **more: Any) -> form.Answers:
    return form.read(institute, {**CHILD, **more}, agreed=True)


def course_in(institute: Institute, name: str = "Class 10") -> Any:
    return courses.save_course(institute, make("Desk"), {"name": name, "subjects": ["Maths"]})


def batch_in(institute: Institute, course: Any, **more: Any) -> Any:
    values = {"name": "10-A", "days": [1, 3], "starts": time(7), "ends": time(9), "seats": 30}
    return courses.save_batch(institute, make("Desk"), {**values, "course": course.pk, **more})


def sent_to(institute: Institute, course: Any, sender: User | None = None, **more: Any) -> Any:
    return registrations.send(
        institute,
        sender or make("Suresh Shah"),
        answers(institute, **more),
        course=course.pk,
        for_self=False,
        language="en",
    )


def student_in(institute: Institute) -> dict[str, Any]:
    """A course, a batch, a student in it with a connected parent, and a waiting registration."""
    course = course_in(institute)
    batch = batch_in(institute, course)
    parent = make("Suresh Shah")
    student = registrations.accept(sent_to(institute, course, parent), make("Desk"), batch=batch.pk)
    access = students.StudentAccess.objects.of(institute).get(student=student)
    waits = sent_to(institute, course, name="Ravi Shah")
    picture = student_papers.add(student, make("Desk"), "photo", "", photo((30, 40)))
    return {
        "course": course,
        "batch": batch,
        "student": student,
        "access": access,
        "parent": parent,
        "registration": waits,
        "photo": picture,
        "page_picture": pages.add_picture(institute, "picture", photo((30, 20))),
    }
