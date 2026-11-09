"""Background search work (slice 010, research R8): embeddings, cascaded re-indexing, nightly prune.

`embed_pending` runs after any change that left embeddings pending and every 2 minutes from beat, so
items missed while the worker was down are picked up when it returns (FR-027).
"""

from __future__ import annotations

import logging
from uuid import UUID

from celery import shared_task

from . import indexing

log = logging.getLogger(__name__)


@shared_task(name="search.embed_pending", ignore_result=True)
def embed_pending() -> int:
    written = indexing.embed_pending()
    if written:
        log.info("search: %d embeddings written", written)
    return written


@shared_task(name="search.reindex", ignore_result=True)
def reindex(kind: str, keys: list[str]) -> None:
    for key in keys:
        indexing.index_item(kind, UUID(key))


@shared_task(name="search.prune", ignore_result=True)
def prune() -> None:
    log.info("search: pruned %d lexicon words", indexing.prune())


def schedule_reindex(kind: str, keys: list[UUID]) -> None:
    """After the current transaction commits (no task for a rolled-back change)."""
    if keys:
        payload = [str(key) for key in dict.fromkeys(keys)]
        indexing.after_commit(lambda: reindex.delay(kind, payload))


indexing.on_pending = lambda: embed_pending.delay()
