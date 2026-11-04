from __future__ import annotations

from typing import Any

from django.core.exceptions import ValidationError
from wagtail import blocks
from wagtail.blocks.struct_block import StructBlockValidationError
from wagtail.snippets.blocks import SnippetChooserBlock

from videos.youtube import youtube_id

from .common import IMAGE_SCHEMA, ImageBlock, LibraryBlock, image_payload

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
    """#14 Video embed — a library video (self-hosted or YouTube) or a YouTube link (004 R14).

    Server-rendered facade only (002 R16): library videos play in the embed page's iframe.
    Existing YouTube blocks keep their JSON shape (`video_id`).
    """

    api_component = "VideoBlock"
    api_fields = {
        "video_id": {"type": "string", "description": "YouTube id (YouTube links)"},
        "video": {"type": ["string", "null"], "description": "Embed token (library videos)"},
        "embed_url": {"type": ["string", "null"], "description": "Locale-free embed page path"},
        "duration_seconds": {"type": ["number", "null"]},
        "aspect_ratio": {"type": "number"},
        "poster": {"oneOf": [IMAGE_SCHEMA, {"type": "null"}]},
    }

    provider = blocks.ChoiceBlock(
        choices=[("library", "From the video library"), ("youtube", "YouTube link")],
        default="youtube",
    )
    video = SnippetChooserBlock("videos.VideoAsset", required=False, help_text="Library videos")
    url = YouTubeURLBlock(required=False, help_text="YouTube links")
    title = blocks.CharBlock(max_length=120, help_text="Used for the play button and the player")
    caption = blocks.CharBlock(required=False, default="", max_length=200)
    poster = ImageBlock(
        optional=True,
        widths=(480, 800, 1200),
        help_text="Optional; otherwise the video's own poster (or YouTube's thumbnail for links)",
    )

    class Meta:
        icon = "media"
        label = "Video embed"

    def clean(self, value: Any) -> Any:
        value = super().clean(value)
        if value.get("provider") == "library" and not value.get("video"):
            raise StructBlockValidationError({"video": ValidationError("Choose a video.")})
        if value.get("provider") == "youtube" and not value.get("url"):
            raise StructBlockValidationError({"url": ValidationError("Enter the YouTube link.")})
        return value

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any]:
        data = super().get_api_representation(value, context)
        asset = value.get("video") if value.get("provider") == "library" else None
        data["video_id"] = "" if asset is not None else youtube_id(value.get("url") or "") or ""
        if asset is None or not asset.is_playable:
            data.update(video=None, embed_url=None, duration_seconds=None, aspect_ratio=16 / 9)
            return data
        data["video"] = asset.embed_token
        data["embed_url"] = f"/embed/video/{asset.embed_token}"
        data["duration_seconds"] = asset.duration_seconds
        data["aspect_ratio"] = round(asset.aspect_ratio, 4)
        if not data.get("poster"):
            data["poster"] = image_payload(asset.poster, "", (480, 800, 1200))
        return data
