"""Meaning-based neighbours (slice 010, research R10, R11): similar answered Questions while asking,
related courses and Questions, and answers about a lesson's topic. Thresholds and sizes are backend
settings; every list passes the public rules (research R7).
"""

from __future__ import annotations

from uuid import UUID

from django.conf import settings

from . import embedder, semantic
from .models import Kind
from .results import public_subset


def similar_questions(text: str, *, limit: int = 5) -> list[UUID]:
    """Public Questions close in meaning to a draft question (never stored or cached, FR-018)."""
    vector = embedder.embed_query(text, use_cache=False)
    if vector is None:
        return []
    found = semantic.nearest_to_vector(
        vector,
        [Kind.QUESTION.value],
        min_similarity=float(settings.SEARCH["SIMILAR_MIN"]),
        limit=limit * 2,
    )[Kind.QUESTION.value]
    keys = [key for key, _ in found]
    public = public_subset(Kind.QUESTION.value, keys)
    return [key for key in keys if key in public][:limit]


def _neighbours(kind: str, key: UUID, target: str, minimum: float, limit: int) -> list[UUID]:
    found = semantic.nearest_to_item(kind, key, [target], min_similarity=minimum, limit=limit * 2)
    keys = [k for k, _ in found[target]]
    public = public_subset(target, keys)
    return [k for k in keys if k in public][:limit]


def fill(first: list[UUID], kind: str, key: UUID, limit: int) -> list[UUID]:
    """`first` (manual or rule-based choices, in order), then the most similar items of the same
    kind, never the item itself and never twice, up to `limit` (FR-019, FR-020)."""
    chosen = [k for k in dict.fromkeys(first) if k != key][:limit]
    if len(chosen) < limit:
        minimum = float(settings.SEARCH["RELATED_MIN"])
        for extra in _neighbours(kind, key, kind, minimum, limit + len(chosen) + 1):
            if extra not in chosen and extra != key:
                chosen.append(extra)
            if len(chosen) == limit:
                break
    return chosen


def lesson_questions(lesson_key: UUID, *, limit: int = 3) -> list[UUID]:
    """Answered Questions about a lesson's topic, or nothing when none is close enough (FR-021)."""
    minimum = float(settings.SEARCH["LESSON_QA_MIN"])
    return _neighbours(Kind.LESSON.value, lesson_key, Kind.QUESTION.value, minimum, limit)
