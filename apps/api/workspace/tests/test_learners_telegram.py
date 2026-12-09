"""Slice 020 US4: Telegram and verified phones in Reports → Learners (FR-024, FR-026)."""

from __future__ import annotations

import csv
import io
from typing import Any

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from accounts import roles
from courses.tests.factories import site
from telegram.models import TelegramAccount

from .test_workspace_pages import LEARNERS, client_for, html

pytestmark = pytest.mark.django_db
NAMES = ("Asha", "Bhavya", "Chirag", "Dev", "Esha")
TG_ID = 811_000_000


def member(name: str, phone: str = "", *, verified: bool = False, **telegram: Any) -> None:
    user = get_user_model().objects.create_user(
        email=f"{name.lower()}@example.com", password="x-Pass-12345", full_name=name, phone=phone
    )
    if verified:
        user.verified_phone = phone
        user.save()
    if telegram:
        state = telegram["telegram"]
        TelegramAccount.objects.create(
            user=user,
            tg_user_id=TG_ID + user.pk,
            updates_off_at=timezone.now() if state in {"off", "blocked"} else None,
            blocked_at=timezone.now() if state == "blocked" else None,
        )


@pytest.fixture
def admin():
    site()
    member("Asha", "+919800000001", verified=True, telegram="connected")
    member("Bhavya", "+919800000002", telegram="connected")
    member("Chirag", "+919800000003", verified=True, telegram="off")
    member("Dev", telegram="blocked")
    member("Esha")
    return client_for(roles.ADMIN)


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("telegram=connected", {"Asha", "Bhavya"}),
        ("telegram=off", {"Chirag"}),
        ("telegram=blocked", {"Dev"}),
        ("telegram=missing&role=learners", {"Esha"}),
        ("verified=yes", {"Asha", "Chirag"}),
        ("verified=no&role=learners", {"Bhavya", "Dev", "Esha"}),
        ("verified=yes&telegram=connected", {"Asha"}),
        ("telegram=nonsense&verified=maybe", set(NAMES)),
    ],
)
def test_each_filter_lists_exactly_its_members(admin, query, expected):
    page = html(admin, f"{LEARNERS}?{query}")
    assert {name for name in NAMES if f">{name}</a>" in page} == expected


def test_the_csv_has_both_facts_and_never_the_telegram_id(admin):
    response = admin.get(f"{LEARNERS}?export=csv&role=learners")
    body = b"".join(response.streaming_content).decode()
    rows = {row["Name"]: row for row in csv.DictReader(io.StringIO(body))}
    assert (rows["Asha"]["Phone verified"], rows["Asha"]["Telegram"]) == ("Yes", "Connected")
    assert (rows["Dev"]["Phone verified"], rows["Dev"]["Telegram"]) == ("", "Bot blocked")
    assert rows["Esha"]["Telegram"] == "Not connected"
    assert str(TG_ID)[:6] not in body


def test_the_learner_page_shows_both_facts(admin):
    user = get_user_model().objects.get(full_name="Asha")
    page = html(admin, f"{LEARNERS}{user.pk}/")
    assert "+919800000001 (verified)" in page
    assert "<dt>Telegram</dt><dd>Connected</dd>" in page
    assert str(TG_ID + user.pk) not in page


def test_other_roles_are_still_refused(admin):
    reviewer = client_for(roles.REVIEWER)
    assert reviewer.get(f"{LEARNERS}?telegram=connected").status_code in (302, 403)
