"""Video library operations shared by the admin pages and the API (constitution I: one backend)."""

from __future__ import annotations

import logging
from typing import Any

from django.core.files.images import ImageFile
from django.db import transaction
from wagtail.images import get_image_model
from wagtail.log_actions import log
from wagtail.models import Collection

from .models import Provider, Status, VideoAsset
from .youtube import youtube_id

logger = logging.getLogger(__name__)
POSTER_COLLECTION = "Video posters"


def poster_collection() -> Collection:
    root = Collection.get_first_root_node()
    existing = root.get_children().filter(name=POSTER_COLLECTION).first()
    return existing or root.add_child(name=POSTER_COLLECTION)


def save_poster(video: VideoAsset, path: str, *, title: str | None = None) -> None:
    """Store a poster frame as a Wagtail image (gets AVIF/WebP renditions like every image)."""
    image_model = get_image_model()
    old = video.poster if not video.poster_is_custom else None
    with open(path, "rb") as handle:
        image = image_model(title=title or f"Poster · {video.title}"[:255],
                            collection=poster_collection())  # fmt: skip
        image.file.save(f"video-{video.pk}-poster.jpg", ImageFile(handle), save=False)
        image.save()
    video.poster = image
    video.poster_is_custom = False
    video.save(update_fields=["poster", "poster_is_custom", "updated_at"])
    if old is not None:
        old.delete()


@transaction.atomic
def add_youtube(*, user: Any, url: str, title: str, duration_seconds: float) -> VideoAsset:
    vid = youtube_id(url)
    if vid is None:
        raise ValueError("not a YouTube link")
    video = VideoAsset.objects.create(
        title=title, provider=Provider.YOUTUBE, youtube_id=vid, status=Status.READY,
        duration_seconds=duration_seconds, created_by=user,
    )  # fmt: skip
    log(instance=video, action="wagtail.create", user=user)
    from .tasks import fetch_youtube_poster

    transaction.on_commit(lambda: fetch_youtube_poster.delay(video.pk))
    return video


def switch_provider(video: VideoAsset, provider: str, *, user: Any) -> None:
    if provider not in video.available_providers:
        raise ValueError(f"{provider} is not available for this video")
    if provider == video.provider:
        return
    video.provider = provider
    video.save(update_fields=["provider", "updated_at"])
    log(instance=video, action="videos.provider_switch", user=user,
        data={"provider": provider})  # fmt: skip
