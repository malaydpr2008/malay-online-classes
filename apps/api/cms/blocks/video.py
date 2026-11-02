from __future__ import annotations

import re
from typing import Any
from urllib.parse import parse_qs, urlparse

from django.core.exceptions import ValidationError
from wagtail import blocks

from .common import ImageBlock, LibraryBlock

YOUTUBE_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")


def youtube_id(url: str) -> str | None:
    """The 11-character id of youtube.com/watch?v=, youtu.be/, /embed/ and /shorts/ URLs."""
    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower().removeprefix("www.").removeprefix("m.")
    candidate = ""
    if host == "youtu.be":
        candidate = parsed.path.strip("/").split("/")[0]
    elif host in {"youtube.com", "youtube-nocookie.com"}:
        if parsed.path == "/watch":
            candidate = (parse_qs(parsed.query).get("v") or [""])[0]
        elif parsed.path.startswith(("/embed/", "/shorts/", "/live/")):
            candidate = parsed.path.split("/")[2]
    return candidate if YOUTUBE_ID.match(candidate) else None


class YouTubeURLBlock(blocks.URLBlock):
    def clean(self, value: Any) -> Any:
        value = super().clean(value)
        if value and youtube_id(value) is None:
            raise ValidationError(
                "Enter a YouTube video link (youtube.com/watch?v=… or youtu.be/…)."
            )
        return value


class VideoBlock(LibraryBlock):
    """#14 Video embed — YouTube, click-to-load facade (uploaded videos: slice 004)."""

    api_component = "VideoBlock"
    api_fields = {"video_id": {"type": "string"}}

    provider = blocks.ChoiceBlock(choices=[("youtube", "YouTube")], default="youtube")
    url = YouTubeURLBlock()
    title = blocks.CharBlock(max_length=120, help_text="Used for the play button and the player")
    caption = blocks.CharBlock(required=False, default="", max_length=200)
    poster = ImageBlock(
        optional=True, widths=(480, 800, 1200), help_text="Optional; YouTube's thumbnail otherwise"
    )

    class Meta:
        icon = "media"
        label = "Video embed"

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any]:
        data = super().get_api_representation(value, context)
        data["video_id"] = youtube_id(value.get("url") or "") or ""
        return data
