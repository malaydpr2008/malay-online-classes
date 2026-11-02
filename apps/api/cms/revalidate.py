"""Coalesced CMS → web update signal (contracts/revalidation.md)."""

from __future__ import annotations

import logging

from django.conf import settings
from django.core.cache import cache
from django.db import transaction

logger = logging.getLogger(__name__)

COALESCE_KEY = "cms:revalidate"
COALESCE_SECONDS = 2


def _enqueue() -> None:
    from .tasks import revalidate_web

    # one task per burst (e.g. a bulk publish); the task runs ~1 s later and covers them all
    if cache.add(COALESCE_KEY, 1, COALESCE_SECONDS):
        revalidate_web.apply_async(countdown=1)


def schedule() -> None:
    """Ask the website to refetch CMS content once the current transaction commits."""
    if not settings.CMS_REVALIDATE_SECRET:
        logger.debug("cms: CMS_REVALIDATE_SECRET is empty, not signalling the website")
        return
    transaction.on_commit(_enqueue)
