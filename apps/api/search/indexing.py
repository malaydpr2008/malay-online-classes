"""Keeping the search index in step with content (slice 010, research R8).

``index_item`` rewrites one item's rows in every language from its current public versions: word
data at once, the meaning embedding marked pending when its passage text changed. ``embed_pending``
computes pending embeddings in batches (the Celery task and ``search_index --embed`` both call it).
Nothing here is trusted for visibility: reads re-apply the public rules (research R7).
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from django.conf import settings
from django.contrib.postgres.search import SearchVector
from django.db import transaction
from django.db.models import Exists, F, Func, OuterRef, Q, Value

from . import embedder
from .documents import Version, public_keys, versions
from .models import Kind, SearchDocument, SearchEmbedding, SearchTerm
from .results import forget_rows

log = logging.getLogger(__name__)

CONFIGS = {"en": "english", "hi": "simple"}  # Postgres has no Hindi stemmer (research R3)
EMBED_BATCH = 32
MAX_ATTEMPTS = 3

# Set by tasks.py: called after a commit that left embeddings pending (US6). None: nothing scheduled
on_pending: Callable[[], None] | None = None


def after_commit(callback: Callable[[], object]) -> None:
    """Run after the current transaction commits; at once when `SEARCH["ON_COMMIT"]` is off (tests,
    whose transactions never commit)."""
    if settings.SEARCH.get("ON_COMMIT", True):
        transaction.on_commit(callback)
    else:
        callback()


def _vector(version: Version) -> Any:
    config = CONFIGS.get(version.locale, "simple")
    parts = [(version.a, "A"), (version.b, "B"), (version.c, "C"), (version.d, "D")]
    vectors = [
        SearchVector(Func(Value(text), function="unaccent"), weight=weight, config=config)
        for text, weight in parts
        if text
    ]
    combined: Any = vectors[0]
    for vector in vectors[1:]:
        combined = combined + vector
    return combined


def _add_words(locale: str, words: Iterable[str]) -> None:
    SearchTerm.objects.bulk_create(
        [SearchTerm(word=w, locale=locale) for w in words], ignore_conflicts=True, batch_size=1000
    )


def index_item(kind: str, key: UUID) -> bool:
    """Rewrite one item's rows; returns True when it is public (indexed), False when removed."""
    forget_rows(kind, key)
    found = versions(kind, key)
    if not found:
        remove_item(kind, key)
        return False
    pending = False
    with transaction.atomic():
        for version in found:
            doc, created = SearchDocument.objects.get_or_create(
                kind=kind,
                key=key,
                locale=version.locale,
                defaults={
                    "object_id": version.object_id,
                    "course_key": version.course_key,
                    "vector": "",
                    "embed_hash": version.embed_hash,
                },
            )
            changed = created or doc.embed_hash != version.embed_hash
            SearchDocument.objects.filter(pk=doc.pk).update(
                object_id=version.object_id,
                course_key=version.course_key,
                vector=_vector(version),
                embed_hash=version.embed_hash,
                embed_attempts=0 if changed else F("embed_attempts"),
            )
            _add_words(version.locale, version.all_words)
            pending = pending or changed
        stale = SearchDocument.objects.filter(kind=kind, key=key).exclude(
            locale__in=[v.locale for v in found]
        )
        SearchEmbedding.objects.filter(
            kind=kind, key=key, locale__in=list(stale.values_list("locale", flat=True))
        ).delete()
        stale.delete()
        if pending and on_pending is not None:
            after_commit(on_pending)
    return True


def remove_item(kind: str, key: UUID) -> None:
    forget_rows(kind, key)
    SearchDocument.objects.filter(kind=kind, key=key).delete()
    SearchEmbedding.objects.filter(kind=kind, key=key).delete()


@dataclass
class RebuildResult:
    indexed: int = 0
    removed: int = 0


def rebuild(
    kind: str | None = None, *, progress: Callable[[str], None] | None = None
) -> RebuildResult:
    """Re-index every public item (upserts, no truncation: search keeps answering), drop others."""
    result = RebuildResult()
    for k in [kind] if kind else [c.value for c in Kind]:
        keys = public_keys(k)
        for n, key in enumerate(keys, 1):
            if index_item(k, key):
                result.indexed += 1
            if progress and n % 200 == 0:
                progress(f"{k}: {n}/{len(keys)}")
        gone = SearchDocument.objects.filter(kind=k).exclude(key__in=keys)
        result.removed += gone.values("key").distinct().count()
        SearchEmbedding.objects.filter(kind=k).exclude(key__in=keys).delete()
        gone.delete()
    return result


def pending_documents() -> Q:
    """Documents whose embedding is missing, stale or from another model (and not given up on)."""
    current = embedder.model_id() or ""
    fresh = SearchEmbedding.objects.filter(
        kind=OuterRef("kind"),
        key=OuterRef("key"),
        locale=OuterRef("locale"),
        embed_hash=OuterRef("embed_hash"),
        model=current,
    )
    return Q(~Exists(fresh)) & Q(embed_attempts__lt=MAX_ATTEMPTS)


def embed_pending(limit: int | None = None) -> int:
    """Compute pending embeddings in batches; returns how many were written."""
    model = embedder.model_id()
    if model is None:
        return 0
    docs = SearchDocument.objects.filter(pending_documents()).order_by("updated_at")
    if limit is not None:
        docs = docs[:limit]
    written = 0
    batch: list[SearchDocument] = []
    for doc in docs.iterator(chunk_size=EMBED_BATCH * 4):
        batch.append(doc)
        if len(batch) == EMBED_BATCH:
            written += _embed_batch(batch, model)
            batch = []
    if batch:
        written += _embed_batch(batch, model)
    return written


def _embed_batch(docs: list[SearchDocument], model: str) -> int:
    texts: list[str] = []
    kept: list[SearchDocument] = []
    for doc in docs:
        version = next((v for v in versions(doc.kind, doc.key) if v.locale == doc.locale), None)
        if version is None:
            # this language version is gone (a Hindi translation unpublished): re-index the item,
            # which drops only stale languages, or the whole item when it is no longer public
            index_item(doc.kind, doc.key)
            continue
        if version.embed_hash != doc.embed_hash:  # changed since: re-index first (cheap)
            index_item(doc.kind, doc.key)
            doc.embed_hash = version.embed_hash
        texts.append(version.passage)
        kept.append(doc)
    if not kept:
        return 0
    try:
        vectors = embedder.embed_passages(texts)
    except Exception:
        log.exception("search: embedding a batch of %d failed", len(kept))
        SearchDocument.objects.filter(pk__in=[d.pk for d in kept]).update(
            embed_attempts=F("embed_attempts") + 1
        )
        return 0
    for doc, vector in zip(kept, vectors, strict=True):
        SearchEmbedding.objects.update_or_create(
            kind=doc.kind,
            key=doc.key,
            locale=doc.locale,
            defaults={"embedding": vector.tolist(), "embed_hash": doc.embed_hash, "model": model},
        )
    return len(kept)


def status() -> dict[str, dict[str, int]]:
    """Per kind: documents, embeddings up to date, pending, failed (FR-025)."""
    out: dict[str, dict[str, int]] = {}
    pending_q = pending_documents()
    for kind in Kind:
        docs = SearchDocument.objects.filter(kind=kind)
        total = docs.count()
        pending = docs.filter(pending_q).count()
        failed = docs.filter(embed_attempts__gte=MAX_ATTEMPTS).count()
        out[kind.value] = {
            "documents": total,
            "embedded": total - pending - failed,
            "pending": pending,
            "failed": failed,
        }
    return out


def prune() -> int:
    """Drop lexicon words no document contains any more (nightly); returns how many were removed."""
    from django.db import connection

    with connection.cursor() as cursor:
        cursor.execute(
            """
            DELETE FROM search_searchterm t
            WHERE NOT EXISTS (
                SELECT 1 FROM search_searchdocument d
                WHERE d.locale = t.locale
                  AND d.vector @@ to_tsquery(
                      CASE d.locale WHEN 'en' THEN 'english' ELSE 'simple' END::regconfig,
                      quote_literal(t.word)
                  )
            )
            """
        )
        return cursor.rowcount
