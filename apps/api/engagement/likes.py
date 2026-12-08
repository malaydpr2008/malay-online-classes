"""Likes and the display threshold (FR-001 to FR-005). Every public count passes `public_count`."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from django.contrib.contenttypes.models import ContentType
from django.core.cache import cache
from django.db.models import Count

from core.languages import anchors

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


def public_counts(
    model: Any, pages: Iterable[Any], *, anchored: bool = True
) -> dict[int, int | None]:
    """Public counts for many pages of one type (any language version), keyed by the given pages'
    pks; rows are read at each item's anchor (`targets`), or at the pages themselves when
    `anchored` is False (articles: their original version, ADR-0016). Two queries (cards)."""
    pages = list(pages)
    if anchored:
        first = anchors(model, [page.translation_key for page in pages])
    else:
        first = {page.translation_key: page.pk for page in pages}
    rows = (
        Like.objects.filter(
            content_type=ContentType.objects.get_for_model(model),
            object_id__in=list(first.values()),
        )
        .values("object_id")
        .annotate(total=Count("id"))
    )
    totals = {row["object_id"]: row["total"] for row in rows}
    return {
        page.pk: public_count(totals.get(first.get(page.translation_key, page.pk), 0))
        for page in pages
    }


def state(user: Any, target: Target) -> dict[str, Any]:
    liked = user.is_authenticated and Like.objects.filter(user=user, **target.filter).exists()
    return {"like_count": public_count(count_for(target)), "liked": liked}


def like(user: Any, target: Target) -> dict[str, Any]:
    Like.objects.get_or_create(user=user, **target.filter)
    return state(user, target)


def unlike(user: Any, target: Target) -> dict[str, Any]:
    Like.objects.filter(user=user, **target.filter).delete()
    return state(user, target)
