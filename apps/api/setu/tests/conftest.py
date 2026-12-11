from __future__ import annotations

import io
import itertools
from datetime import timedelta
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
