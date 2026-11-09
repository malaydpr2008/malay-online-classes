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
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute(f"SET LOCAL hnsw.ef_search = {EF_SEARCH}")
        cursor.execute("SET LOCAL hnsw.iterative_scan = relaxed_order")
        for kind in kinds:
            keys = restrict.get(kind) if restrict is not None else None
            if keys is not None and not keys:
                continue
            key_sql = "AND key = ANY(%(keys)s::uuid[])" if keys is not None else ""
            # two rows per item at most (en, hi): fetch enough to fill `limit` distinct items
            cursor.execute(
                # key_sql is a fixed fragment; every value is a parameter
                f"""
                SELECT key, 1 - (embedding <=> %(v)s::vector) AS sim
                FROM search_searchembedding
                WHERE kind = %(kind)s {key_sql}
                ORDER BY embedding <=> %(v)s::vector
                LIMIT %(n)s
                """,  # noqa: S608
                {
                    "v": literal,
                    "kind": kind,
                    "n": limit * 2 + 2,
                    "keys": [str(k) for k in keys or []],
                },
            )
            # relaxed_order may return rows slightly out of order: filter, best per key, sort
            best: dict[UUID, float] = {}
            for raw_key, sim in cursor.fetchall():
                item = raw_key if isinstance(raw_key, UUID) else UUID(str(raw_key))
                if sim < min_similarity or (exclude is not None and (kind, item) == exclude):
                    continue
                best[item] = max(float(sim), best.get(item, -1.0))
            ranked = sorted(best.items(), key=lambda pair: (-pair[1], str(pair[0])))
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
