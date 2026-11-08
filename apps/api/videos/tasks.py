"""Video background tasks (research R4). `process` runs on the "video" queue.

Transcodes outlive Redis' visibility timeout, so `process` is not acks_late; `recover_stale`
re-queues work whose worker died (no heartbeat for VIDEO_STALE_SECONDS), up to VIDEO_MAX_ATTEMPTS.
"""

from __future__ import annotations

import json
import logging
import tempfile
import time
import urllib.parse
import urllib.request
from datetime import timedelta
from pathlib import Path

from celery import shared_task
from django.conf import settings
from django.utils import timezone

from .models import Status, VideoAsset

YOUTUBE_IMAGE_HOSTS = {"i.ytimg.com", "i9.ytimg.com"}

logger = logging.getLogger(__name__)


@shared_task(name="videos.process", acks_late=False)
def process(asset_id: int) -> None:
    from .pipeline import run

    run(asset_id)


@shared_task(name="videos.recover_stale")
def recover_stale() -> int:
    """Re-queue processing whose worker vanished; fail it after the last attempt."""
    cutoff = timezone.now() - timedelta(seconds=settings.VIDEO_STALE_SECONDS)
    requeued = 0
    for video in VideoAsset.objects.filter(status=Status.PROCESSING, heartbeat_at__lt=cutoff):
        if video.attempts >= settings.VIDEO_MAX_ATTEMPTS:
            video.mark_failed("Processing was interrupted too often. Use Retry to try again.")
            continue
        video.heartbeat_at = timezone.now()  # not picked again before the new run starts
        video.save(update_fields=["heartbeat_at", "updated_at"])
        process.delay(video.pk)
        requeued += 1
    return requeued


@shared_task(name="videos.purge_stale_uploads")
def purge_stale_uploads() -> int:
    """Delete unfinished tus uploads older than 24 hours (FR-006) from tusd's file store."""
    root = Path(settings.UPLOADS_ROOT)
    if not root.is_dir():
        return 0
    cutoff = time.time() - settings.VIDEO_UPLOAD_TTL_SECONDS
    removed = 0
    for info in root.glob("*.info"):
        if info.stat().st_mtime >= cutoff:
            continue
        data_file = info.with_suffix("")
        try:
            meta = json.loads(info.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            meta = {}
        if data_file.exists() and meta.get("Size") and data_file.stat().st_size >= meta["Size"]:
            continue  # finished but not yet moved by the hook: leave it
        if data_file.exists() and data_file.stat().st_mtime >= cutoff:
            continue  # still receiving chunks
        data_file.unlink(missing_ok=True)
        info.unlink(missing_ok=True)
        removed += 1
    if removed:
        logger.info("videos: removed %s unfinished uploads older than 24 h", removed)
    return removed


@shared_task(name="videos.fetch_youtube_poster")
def fetch_youtube_poster(asset_id: int, url: str = "") -> None:
    """Use YouTube's thumbnail as the poster of a YouTube asset (US3-1), unless one is set.

    With `url` (the playlist sync, 007a R10) the thumbnail replaces an earlier automatic poster;
    a custom poster is never replaced, and only YouTube's image host is fetched.
    """
    from .services import save_poster

    video = VideoAsset.objects.filter(pk=asset_id).exclude(youtube_id="").first()
    if video is None or not settings.VIDEO_FETCH_YOUTUBE_POSTERS:
        return
    if video.poster_is_custom or (video.poster_id and not url):
        return
    if url and urllib.parse.urlparse(url).hostname not in YOUTUBE_IMAGE_HOSTS:
        return
    defaults = [
        f"https://i.ytimg.com/vi/{video.youtube_id}/{n}.jpg" for n in ("maxresdefault", "hqdefault")
    ]
    for candidate in [url] if url else defaults:  # https on YouTube's image hosts only
        try:
            with urllib.request.urlopen(candidate, timeout=10) as response:  # noqa: S310
                data = response.read()
        except OSError:
            continue
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as handle:
            handle.write(data)
        try:
            save_poster(video, handle.name, title=f"Poster · {video.title}")
        finally:
            Path(handle.name).unlink(missing_ok=True)
        return
