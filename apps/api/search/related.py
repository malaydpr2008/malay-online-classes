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
