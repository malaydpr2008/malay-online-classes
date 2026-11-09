"""Meaning matches over stored embeddings (slice 010, research R5, R10).

Cosine similarity through pgvector's HNSW index, one query per kind (an index scan filtered by kind;
pgvector's iterative scan keeps it from running short). An item can have an English and a Hindi
embedding; it counts once, with its best similarity.
"""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from django.db import connection, transaction

from cms.paths import DEFAULT_LANGUAGE

from .models import SearchEmbedding

EF_SEARCH = 100


def _literal(vector: Sequence[float]) -> str:
    return "[" + ",".join(f"{x:.6f}" for x in vector) + "]"


def nearest_to_vector(
    vector: Sequence[float],
    kinds: list[str],
    *,
    min_similarity: float,
    limit: int,
    exclude: tuple[str, UUID] | None = None,
    restrict: dict[str, list[UUID]] | None = None,
) -> dict[str, list[tuple[UUID, float]]]:
    """kind → [(key, similarity)], most similar first, only at or above `min_similarity`."""
    out: dict[str, list[tuple[UUID, float]]] = {kind: [] for kind in kinds}
    literal = _literal(vector)
    # Without a restriction all kinds share one index scan (one round trip); with one (catalog,
    # answers), each kind is searched among its allowed keys.
    groups: list[tuple[list[str], list[UUID] | None]] = (
        [(kinds, None)] if restrict is None else [([k], restrict.get(k, [])) for k in kinds]
    )
    best: dict[str, dict[UUID, float]] = {kind: {} for kind in kinds}
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute(f"SET LOCAL hnsw.ef_search = {EF_SEARCH * len(kinds)}")
        cursor.execute("SET LOCAL hnsw.iterative_scan = relaxed_order")
        for group_kinds, keys in groups:
            if keys is not None and not keys:
                continue
            key_sql = "AND key = ANY(%(keys)s::uuid[])" if keys is not None else ""
            # two rows per item at most (en, hi): fetch enough to fill `limit` items of each kind
            cursor.execute(
                # key_sql is a fixed fragment; every value is a parameter
                f"""
                SELECT kind, key, 1 - (embedding <=> %(v)s::vector) AS sim
                FROM search_searchembedding
                WHERE kind = ANY(%(kinds)s) {key_sql}
                ORDER BY embedding <=> %(v)s::vector
                LIMIT %(n)s
                """,  # noqa: S608
                {
                    "v": literal,
                    "kinds": group_kinds,
                    "n": (limit * 2 + 2) * len(group_kinds),
                    "keys": [str(k) for k in keys or []],
                },
            )
            # relaxed_order may return rows slightly out of order: filter, best per key, sort
            for kind, raw_key, sim in cursor.fetchall():
                item = raw_key if isinstance(raw_key, UUID) else UUID(str(raw_key))
                if sim < min_similarity or (exclude is not None and (kind, item) == exclude):
                    continue
                best[kind][item] = max(float(sim), best[kind].get(item, -1.0))
    for kind in kinds:
        ranked = sorted(best[kind].items(), key=lambda pair: (-pair[1], str(pair[0])))
        out[kind] = ranked[:limit]
    return out


def item_vector(kind: str, key: UUID) -> list[float] | None:
    """The item's English (source) embedding, else any language's."""
    rows = SearchEmbedding.objects.filter(kind=kind, key=key).values_list("locale", "embedding")
    by_locale = {locale: vector for locale, vector in rows}
    vector = by_locale.get(DEFAULT_LANGUAGE) or next(iter(by_locale.values()), None)
    return None if vector is None else [float(x) for x in vector]


def nearest_to_item(
    kind: str,
    key: UUID,
    kinds: list[str],
    *,
    min_similarity: float,
    limit: int,
) -> dict[str, list[tuple[UUID, float]]]:
    """Items most similar to one item (never itself)."""
    vector = item_vector(kind, key)
    if vector is None:
        return {k: [] for k in kinds}
    return nearest_to_vector(
        vector, kinds, min_similarity=min_similarity, limit=limit, exclude=(kind, key)
    )
