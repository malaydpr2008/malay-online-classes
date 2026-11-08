"""Edit form and panels of a video asset (status with live progress, provider switch, poster)."""

from __future__ import annotations

from typing import Any

from django import forms
from django.urls import reverse
from wagtail.admin.forms import WagtailAdminModelForm
from wagtail.admin.panels import FieldPanel, Panel

from .models import Provider
from .youtube import YOUTUBE_ID, youtube_id

SYNCED_HELP = "Managed by YouTube (playlist sync); edit it on YouTube."


class VideoAssetForm(WagtailAdminModelForm):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if "provider" in self.fields:
            self.fields["provider"].choices = [(Provider.SELF, "Self-hosted"),
                                               (Provider.YOUTUBE, "YouTube")]  # fmt: skip
        if "youtube_id" in self.fields:
            # editors paste a whole link; the model keeps the 11-character id
            self.fields["youtube_id"] = forms.CharField(
                label="YouTube link", required=False, max_length=300,
                help_text="Optional for uploaded videos: a YouTube copy you can switch to.",
            )  # fmt: skip
            if self.instance.youtube_id:
                self.initial["youtube_id"] = f"https://youtu.be/{self.instance.youtube_id}"
        if "poster" in self.fields and self.instance.pk:
            from ytsync.services import video_is_synced

            if video_is_synced(self.instance.pk):  # YouTube's thumbnail, unaltered (ADR-0012)
                self.fields["poster"].disabled = True
                self.fields["poster"].help_text = SYNCED_HELP

    def clean_youtube_id(self) -> str:
        link = (self.cleaned_data.get("youtube_id") or "").strip()
        if not link:
            return ""
        vid = youtube_id(link) or (link if YOUTUBE_ID.match(link) else None)
        if vid is None:
            raise forms.ValidationError(
                "Enter a YouTube video link (youtube.com/watch?v=… or youtu.be/…)."
            )
        return vid

    def clean(self) -> dict[str, Any]:
        cleaned = super().clean()
        vid = cleaned.get("youtube_id")
        provider = cleaned.get("provider")
        if provider == Provider.SELF and not self.instance.stream_path:
            self.add_error("provider", "Self-hosted is available once the uploaded file is ready.")
        if provider == Provider.YOUTUBE and not vid and "youtube_id" not in self.errors:
            self.add_error("provider", "Add a YouTube link first.")
        if vid and not cleaned.get("duration_seconds"):
            self.add_error("duration_seconds", "Enter the duration of the YouTube video.")
        return cleaned

    def save(self, commit: bool = True) -> Any:
        if "poster" in self.changed_data:
            self.instance.poster_is_custom = bool(self.cleaned_data.get("poster"))
        return super().save(commit=commit)


class VideoStatusPanel(Panel):
    """Pipeline status with live progress (static/videos/status.js), Retry and Replace actions."""

    class BoundPanel(Panel.BoundPanel):
        template_name = "videos/admin/status_panel.html"

        def get_context_data(self, parent_context: Any = None) -> dict[str, Any]:
            context = super().get_context_data(parent_context)
            video = self.instance
            add_url = reverse("wagtailsnippets_videos_videoasset:add")
            context.update(
                video=video,
                status_url=f"/api/v1/videos/{video.pk}/status/" if video.pk else "",
                retry_url=f"/api/v1/videos/{video.pk}/retry/" if video.pk else "",
                replace_url=f"{add_url}?asset={video.pk}" if video.pk else "",
            )
            return context


PANELS = [
    VideoStatusPanel(heading="Status"),
    FieldPanel("title"),
    FieldPanel("provider", help_text="Which copy plays on the website. Lessons follow at once."),
    FieldPanel("youtube_id"),
    FieldPanel("duration_seconds", help_text="Set automatically for uploads."),
    FieldPanel("poster", help_text="Leave empty to use the frame chosen automatically."),
]
