"""Announcement filters by when they show and by level (slice 018c US2, FR-007)."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest
from django.urls import reverse
from django.utils import timezone

from accounts import roles
from cms.models import Announcement

from .factories import staff_client

pytestmark = pytest.mark.django_db

URL_NAME = Announcement.snippet_viewset.get_url_name("list")


@pytest.fixture
def announcements() -> None:
    now = timezone.now()
    day = timedelta(days=1)
    Announcement.objects.create(message="Now showing", starts_at=now - day, ends_at=now + day)
    Announcement.objects.create(message="Coming later", starts_at=now + day, ends_at=now + 3 * day)
    Announcement.objects.create(
        message="Already over",
        starts_at=now - 3 * day,
        ends_at=now - day,
        level=Announcement.Level.URGENT,
    )


@pytest.fixture
def admin() -> Any:
    return staff_client("filters-admin@example.com", roles.ADMIN)


@pytest.mark.parametrize(
    ("when", "shown"),
    [("now", "Now showing"), ("scheduled", "Coming later"), ("ended", "Already over")],
)
def test_when_filter(admin: Any, announcements: None, when: str, shown: str) -> None:
    html = admin.get(reverse(URL_NAME), {"when": when}).content.decode()
    for message in ("Now showing", "Coming later", "Already over"):
        assert (message in html) == (message == shown), message


def test_level_filter(admin: Any, announcements: None) -> None:
    html = admin.get(reverse(URL_NAME), {"level": Announcement.Level.URGENT}).content.decode()
    assert "Already over" in html
    assert "Now showing" not in html
