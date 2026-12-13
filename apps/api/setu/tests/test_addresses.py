"""Slice 026c: every address of the service lives under /institute (contracts/addresses.md)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from setu import addresses
from setu.models import Institute, Role
from telegram.texts import site_url

from .conftest import make, open_institute

pytestmark = pytest.mark.django_db

API = Path(__file__).resolve().parents[2]


def test_the_helpers_follow_the_contract() -> None:
    assert addresses.work() == "/institute/work"
    assert addresses.work("ravi") == "/institute/work/ravi"
    assert addresses.work("ravi", "people") == "/institute/work/ravi/people"
    assert addresses.work("ravi", "/documents/new") == "/institute/work/ravi/documents/new"
    assert addresses.register() == "/institute/register"
    assert addresses.join() == "/institute/join"
    assert addresses.join("AB12CD") == "/institute/join/AB12CD"
    assert addresses.invite("tok") == "/institute/invite/tok"
    assert addresses.apply() == "/institute/apply"
    assert addresses.apply("ravi") == "/institute/apply/ravi"
    assert addresses.my(12) == "/institute/my/12"
    assert addresses.for_institutes() == "/institute/for-institutes"


def test_the_language_is_added_by_site_url() -> None:
    assert site_url(addresses.work("ravi"), "hi").endswith("/hi/institute/work/ravi")
    assert site_url(addresses.work("ravi"), "en").endswith("/institute/work/ravi")


def test_the_centre_s_public_page_is_the_brand_page() -> None:
    institute = open_institute((make(), [Role.HEAD.value]))
    assert addresses.public(institute) == f"/institute/{institute.slug}"
    Institute.objects.filter(pk=institute.pk).update(brand_centre=True)
    institute.refresh_from_db()
    assert addresses.public(institute) == "/institute"


def test_reserved_names_are_the_contract_s() -> None:
    assert {
        "gallery", "work", "apply", "invite", "join", "my", "for-institutes", "register",
        "events", "news", "centres",
    } == addresses.RESERVED  # fmt: skip


def test_a_name_is_taken_by_a_reserved_word_or_an_institute() -> None:
    institute = open_institute((make(), [Role.HEAD.value]))
    assert addresses.name_taken("Work")
    assert addresses.name_taken(institute.slug)
    assert not addresses.name_taken("about-us")


# Old addresses may only stand in the redirect table (web) and in history (migrations, tests of old
# links).
OLD = re.compile(r"""(?<!v1)(?<![\w-])/(?:setu|institutes|vidya-setu)(?=[/"'`]|$)""")


def test_the_api_writes_no_old_address() -> None:
    found = []
    for path in sorted(API.rglob("*.py")):
        relative = path.relative_to(API).as_posix()
        if relative.startswith((".venv/", "setu/migrations/")) or "/tests/" in relative:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if OLD.search(line):
                found.append(f"{relative}:{number}: {line.strip()}")
    assert not found, "\n".join(found)
