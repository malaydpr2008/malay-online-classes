"""The Playable: everything a player needs for one video, built at read time (research R12).

Built from the asset plus what the using content adds (lesson markers, captions, transcript), so a
provider switch or re-processing reaches every lesson, block and trailer without touching them.
Never contains the original file.
"""

from __future__ import annotations

from typing import Any, TypedDict

from django.conf import settings

from cms.blocks.common import image_payload

from .models import Provider, VideoAsset

POSTER_WIDTHS = (480, 800, 1280, 1920)


class Marker(TypedDict):
    time: int
    label: str


class Caption(TypedDict):
    language: str
    label: str
    src: str


def media_url(path: str) -> str:
    return f"{settings.MEDIA_URL}{path}" if path else ""


def playable(
    asset: VideoAsset | None,
    *,
    title: str,
    poster_alt: str = "",
    markers: list[Marker] | None = None,
    captions: list[Caption] | None = None,
    transcript: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """The playable for `asset`, or None when it cannot be played (not ready, wrong provider)."""
    if asset is None or not asset.is_playable:
        return None
    is_self = asset.provider == Provider.SELF
    return {
        "provider": asset.provider,
        "title": title,
        "duration_seconds": asset.duration_seconds,
        "aspect_ratio": round(asset.aspect_ratio, 4),
        "has_audio": asset.has_audio,
        "poster": image_payload(asset.poster, poster_alt, POSTER_WIDTHS),
        "hls_url": media_url(f"{asset.stream_path}/master.m3u8") if is_self else None,
        "thumbnails_url": media_url(asset.thumbnails_path) if is_self and asset.thumbnails_path
        else None,
        "youtube_id": asset.youtube_id if asset.provider == Provider.YOUTUBE else None,
        "embed_url": f"/embed/video/{asset.embed_token}",
        "captions": captions or [],
        "markers": markers or [],
        "transcript": transcript,
    }  # fmt: skip
