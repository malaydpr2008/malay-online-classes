from __future__ import annotations

from typing import Any

from django.core.exceptions import ValidationError
from wagtail import blocks

from videos.youtube import youtube_id

from .common import ImageBlock, LibraryBlock

__all__ = ["VideoBlock", "YouTubeURLBlock", "youtube_id"]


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
