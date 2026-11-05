"""Likes and the display threshold (FR-001 to FR-005). Every public count passes `public_count`."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from django.contrib.contenttypes.models import ContentType
from django.core.cache import cache
from django.db.models import Count

from .models import Like
from .targets import Target

THRESHOLD_CACHE_KEY = "engagement:like-threshold"
THRESHOLD_CACHE_SECONDS = 60


def threshold() -> int:
    value: int | None = cache.get(THRESHOLD_CACHE_KEY)
    if value is None:
        from cms.models import SiteSettings

        value = int(SiteSettings.load().like_threshold)
        cache.set(THRESHOLD_CACHE_KEY, value, THRESHOLD_CACHE_SECONDS)
    return value


def clear_threshold() -> None:
    cache.delete(THRESHOLD_CACHE_KEY)


def public_count(count: int) -> int | None:
    """The number the public may see: None below the threshold, for everyone including staff."""
    return count if count >= threshold() else None


def count_for(target: Target) -> int:
    return Like.objects.filter(**target.filter).count()


def public_counts(model: Any, ids: Iterable[int]) -> dict[int, int | None]:
    """Public counts for many pages of one type, in one query (course cards)."""
    ids = list(ids)
    rows = (
        Like.objects.filter(
            content_type=ContentType.objects.get_for_model(model), object_id__in=ids
        )
        .values("object_id")
        .annotate(total=Count("id"))
    )
    totals = {row["object_id"]: row["total"] for row in rows}
    return {pk: public_count(totals.get(pk, 0)) for pk in ids}


def state(user: Any, target: Target) -> dict[str, Any]:
    liked = user.is_authenticated and Like.objects.filter(user=user, **target.filter).exists()
    return {"like_count": public_count(count_for(target)), "liked": liked}


def like(user: Any, target: Target) -> dict[str, Any]:
    Like.objects.get_or_create(user=user, **target.filter)
    return state(user, target)


def unlike(user: Any, target: Target) -> dict[str, Any]:
    Like.objects.filter(user=user, **target.filter).delete()
    return state(user, target)
