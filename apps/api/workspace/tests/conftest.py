from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.utils import timezone

from courses.models import LessonPage
from learning.models import LessonProgress


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()  # the five-minute metric cache and the public-lesson cache
    yield
    cache.clear()


def learners(count: int, prefix: str = "l") -> list[Any]:
    model = get_user_model()
    return [
        model.objects.create_user(email=f"{prefix}{i}@example.com", password="x-Pass-12345")
        for i in range(count)
    ]


def lessons_of(page: Any) -> list[LessonPage]:
    return list(LessonPage.objects.descendant_of(page).order_by("path"))


def touch(
    user: Any,
    lesson: Any,
    *,
    done: bool = False,
    at: datetime | None = None,
    first: datetime | None = None,
) -> LessonProgress:
    """A progress record last touched (and completed, when done) at `at`, first made at `first`."""
    at = at or timezone.now()
    row = LessonProgress.objects.create(
        user=user,
        lesson=lesson,
        percent=100 if done else 10,
        completed_at=at if done else None,
        last_touched_at=at,
    )
    LessonProgress.objects.filter(pk=row.pk).update(created_at=first or at)
    return row


def days_ago(days: float) -> datetime:
    return timezone.now() - timedelta(days=days)
