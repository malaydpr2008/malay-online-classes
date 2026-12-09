"""Slice 019 US5 (FR-019, SC-004): a member's phone, email, bio and answers reach no one else.

Every `/api/v1/` route that answers GET is called as another member and as a visitor, with the
first member's own id in every integer slot (the likeliest leak) and sample values elsewhere.
"""

from __future__ import annotations

import re
import uuid

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import URLPattern, get_resolver

from core.tests.url_walk import PREFIX, _view_class, _walk
from profiles.services import save_answers

pytestmark = pytest.mark.django_db
User = get_user_model()

PHONE = "+919812300077"
EMAIL = "private.member@example.com"
BIO = "Zebracorn bio that must stay private"
CITY = "Quokkapur"
SCHOOL = "Narwhal Senior Secondary"

CONVERTER = re.compile(r"<(?:(\w+):)?(\w+)>")
GROUP = re.compile(r"\(\?P<(\w+)>[^)]*\)")


def _gets() -> list[tuple[str, URLPattern]]:
    found = []
    for route, pattern in _walk(get_resolver().url_patterns):
        if not route.startswith(PREFIX) or "format" in route:
            continue
        view_class = _view_class(pattern)
        actions = getattr(pattern.callback, "actions", None)
        if actions is not None and "get" not in actions:
            continue
        if view_class is not None and actions is None and not hasattr(view_class, "get"):
            continue
        found.append((route, pattern))
    return found


def _path(route: str, owner_pk: int) -> str:
    def fill(kind: str | None, name: str) -> str:
        if kind == "int" or name in {"pk", "id", "user_id"}:
            return str(owner_pk)
        if kind == "uuid":
            return str(uuid.uuid4())
        return "sample"

    path = CONVERTER.sub(lambda m: fill(m.group(1), m.group(2)), route)
    path = GROUP.sub(lambda m: fill(None, m.group(1)), path)
    return "/" + path.replace("^", "").replace("$", "").replace("\\", "")


@pytest.fixture
def owner():
    user = User.objects.create_user(
        email=EMAIL, password="Strong-pass-2026", full_name="Private Member", phone=PHONE
    )
    user.bio = BIO
    user.save(update_fields=["bio"])
    assert save_answers(user, {"city": CITY, "school": SCHOOL, "i-am": ["student"]}) == {}
    return user


def test_the_walk_finds_the_profile_routes():
    routes = {route for route, _ in _gets()}
    assert any("me/profile/" in route for route in routes)
    assert any("me/session/" in route for route in routes)


@pytest.mark.parametrize("who", ["member", "visitor"])
def test_no_endpoint_shows_another_members_private_data(owner, who):
    client = Client(raise_request_exception=False)
    if who == "member":
        other = User.objects.create_user(email="other@example.com", password="Strong-pass-2026")
        client.force_login(other)
    secrets = [PHONE, PHONE[3:], EMAIL, BIO, CITY, SCHOOL]
    leaks = []
    for route, _ in _gets():
        response = client.get(_path(route, owner.pk))
        raw = (
            b"".join(getattr(response, "streaming_content"))  # noqa: B009  (typing only)
            if getattr(response, "streaming", False)
            else response.content
        )
        body = raw.decode("utf-8", errors="replace")
        leaks += [f"{route}: {secret}" for secret in secrets if secret in body]
    assert leaks == []
