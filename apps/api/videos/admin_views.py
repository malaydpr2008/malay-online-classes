"""Admin pages of the video library: resumable upload (R2) and "Add YouTube video" (R13)."""

from __future__ import annotations

from typing import Any

from django import forms
from django.conf import settings
from django.contrib import messages
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import TemplateView
from wagtail.admin.views.generic.base import WagtailAdminTemplateMixin
from wagtail.admin.views.generic.permissions import PermissionCheckedMixin

from . import services
from .models import VideoAsset
from .youtube import youtube_id


class VideoAdminPage(PermissionCheckedMixin, WagtailAdminTemplateMixin, TemplateView):
    header_icon = "media"
    permission_required = "add"

    def get_breadcrumbs_items(self) -> list[dict[str, str]]:
        return [
            *self.breadcrumbs_items,
            {"url": reverse("wagtailsnippets_videos_videoasset:list"), "label": "Videos"},
            {"url": "", "label": self.get_page_title()},
        ]


class UploadView(VideoAdminPage):
    """tus upload page: ticket → resumable upload → live status (static/videos/upload.js)."""

    template_name = "videos/admin/upload.html"
    page_title = "Upload video"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        replace = self.request.GET.get("asset")
        context.update(
            replace=get_object_or_404(VideoAsset, pk=replace) if replace else None,
            max_bytes=settings.VIDEO_MAX_BYTES,
            extensions=",".join(f".{ext}" for ext in settings.VIDEO_EXTENSIONS),
            edit_url_template=reverse("wagtailsnippets_videos_videoasset:edit", args=[0]),
        )
        return context


class YouTubeForm(forms.Form):
    url = forms.URLField(
        label="YouTube link",
        max_length=300,
        help_text="youtube.com/watch?v=…, youtu.be/…, /shorts/… or /live/…",
    )
    title = forms.CharField(max_length=200)
    duration_seconds = forms.FloatField(
        label="Duration (seconds)", min_value=1,
        help_text="Filled in automatically when the video can be read; otherwise type it.",
    )  # fmt: skip

    def clean_url(self) -> str:
        url = self.cleaned_data["url"]
        if youtube_id(url) is None:
            raise forms.ValidationError(
                "Enter a YouTube video link (youtube.com/watch?v=… or youtu.be/…)."
            )
        return url


class YouTubeView(VideoAdminPage):
    template_name = "videos/admin/youtube.html"
    page_title = "Add YouTube video"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context.setdefault("form", YouTubeForm())
        return context

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        form = YouTubeForm(request.POST)
        if not form.is_valid():
            return self.render_to_response(self.get_context_data(form=form))
        video = services.add_youtube(user=request.user, **form.cleaned_data)
        messages.success(request, f"“{video.title}” added from YouTube.")
        return redirect("wagtailsnippets_videos_videoasset:edit", video.pk)
