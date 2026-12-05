"""The one search entry point (slice 010, research R6, R7).

``search()`` fuses two ranked lists per kind with Reciprocal Rank Fusion: word matches (with typo
corrections) and meaning matches (cosine ≥ ``SEMANTIC_MIN``). An item in both lists beats an item in
one. Then only keys that are public now survive. Meaning matching is optional: when the query vector
is missing (off, failing or over budget) the result is word-only and says so (``semantic=False``,
FR-004). Catalog and answers search call it with ``kinds`` and ``restrict``; related lists use
``semantic`` directly.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

from django.conf import settings

from . import embedder, lexical, semantic
from .models import Kind
from .results import public_subset

RRF_K = 60
ALL_KINDS = [
    Kind.COURSE.value,
    Kind.LESSON.value,
    Kind.QUESTION.value,
    Kind.PATH.value,
    Kind.ARTICLE.value,
]


@dataclass
class Outcome:
    query: str
    semantic: bool
    ranked: dict[str, list[UUID]] = field(default_factory=dict)

    def keys(self, kind: str) -> list[UUID]:
        return self.ranked.get(kind, [])


def fuse(*lists: list[UUID]) -> list[UUID]:
    """Reciprocal Rank Fusion: sum of 1 / (k + rank) over the lists an item appears in."""
    scores: dict[UUID, float] = {}
    for ranked in lists:
        for rank, key in enumerate(ranked, 1):
            scores[key] = scores.get(key, 0.0) + 1.0 / (RRF_K + rank)
    return sorted(scores, key=lambda key: (-scores[key], str(key)))


SEMANTIC_FLOOR = 0.75  # candidates fetched; `confident` decides


def confident(found: dict[str, list[tuple[UUID, float]]]) -> dict[str, list[tuple[UUID, float]]]:
    """Meaning matches worth showing: none unless the best one reaches SEMANTIC_MIN, then only those
    within SEMANTIC_MARGIN of it (absolute scores alone can't tell nonsense from a match)."""
    best = max((sim for rows in found.values() for _, sim in rows), default=0.0)
    if best < float(settings.SEARCH["SEMANTIC_MIN"]):
        return {kind: [] for kind in found}
    cut = best - float(settings.SEARCH["SEMANTIC_MARGIN"])
    return {kind: [(key, sim) for key, sim in rows if sim >= cut] for kind, rows in found.items()}


def search(
    text: str,
    *,
    kinds: list[str] | None = None,
    restrict: dict[str, list[UUID]] | None = None,
    use_semantic: bool = True,
) -> Outcome:
    """kind → public item keys, best first (at most ``CANDIDATES`` per kind).

    ``restrict`` limits each kind to the given keys (catalog and answers filters). Language doesn't
    change which items match: every language version is searched; rows are shown in the reader's.
    """
    kinds = kinds or ALL_KINDS
    query = lexical.normalise(text)
    limit = int(settings.SEARCH["CANDIDATES"])
    parsed = lexical.parse(query)
    words = lexical.ranked(parsed, kinds, restrict=restrict, limit=limit)
    vector = embedder.embed_query(query) if use_semantic and not parsed.empty else None
    meanings: dict[str, list[tuple[UUID, float]]] = {kind: [] for kind in kinds}
    if vector is not None:
        meanings = confident(
            semantic.nearest_to_vector(
                vector, kinds, min_similarity=SEMANTIC_FLOOR, limit=limit, restrict=restrict
            )
        )
    outcome = Outcome(query=query, semantic=vector is not None)
    for kind in kinds:
        fused = fuse(words.get(kind, []), [key for key, _ in meanings.get(kind, [])])[:limit]
        public = public_subset(kind, fused)
        outcome.ranked[kind] = [key for key in fused if key in public]
    return outcome
