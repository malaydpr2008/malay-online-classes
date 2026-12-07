"""Video library admin (research R1): status list, upload/YouTube pages, guarded delete."""

from __future__ import annotations

from typing import Any

from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import redirect
from django.template.defaultfilters import filesizeformat
from django.urls import path
from wagtail import hooks
from wagtail.admin.panels import ObjectList
from wagtail.admin.ui.tables import Column, StatusTagColumn
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import DeleteView, SnippetViewSet

from workspace import attention, quick_actions

from . import admin_views
from .admin_panels import PANELS, VideoAssetForm
from .models import Status, VideoAsset


def duration_label(video: VideoAsset) -> str:
    if not video.duration_seconds:
        return "—"
    total = round(video.duration_seconds)
    hours, rest = divmod(total, 3600)
    return f"{hours}:{rest // 60:02d}:{rest % 60:02d}" if hours else f"{rest // 60}:{rest % 60:02d}"


class GuardedDeleteView(DeleteView):
    """Videos used anywhere (lessons, trailers, blocks) cannot be deleted (spec edge case)."""

    def form_valid(self, form: Any) -> HttpResponse:
        if self.usage is not None and self.usage.count():
            messages.error(
                self.request, "This video is in use. Remove it from the content listed below first."
            )
            return redirect(self.usage_url or self.get_success_url())
        return super().form_valid(form)


class VideoViewSet(SnippetViewSet):
    model = VideoAsset
    icon = "media"
    menu_label = "Videos"
    menu_order = 260
    add_to_admin_menu = True
    copy_view_enabled = False
    delete_view_class = GuardedDeleteView
    list_filter = ["status", "provider"]
    search_fields = ["title", "original_name"]
    search_backend_name = None  # plain ORM search on the small library table
    list_per_page = 50
    edit_handler = ObjectList(PANELS, base_form_class=VideoAssetForm)

    @property
    def list_display(self) -> list[Any]:
        return [
            "title",
            Column("provider", label="Provider", accessor="get_provider_display"),
            StatusTagColumn(
                "status", label="Status", accessor="get_status_display", primary=self.is_ready
            ),
            Column("duration", label="Duration", accessor=duration_label),
            Column("size", label="Size",
                   accessor=lambda v: filesizeformat(v.size_bytes) if v.size_bytes else "—"),
            "created_at",
        ]  # fmt: skip

    @staticmethod
    def is_ready(video: VideoAsset) -> bool:
        return video.status == Status.READY

    @property
    def add_view(self) -> Any:
        """ "Add" opens the upload page; YouTube videos have their own page."""
        return admin_views.UploadView.as_view(permission_policy=self.permission_policy)

    def get_urlpatterns(self) -> list[Any]:
        return [
            *super().get_urlpatterns(),
            path("youtube/", admin_views.YouTubeView.as_view(
                permission_policy=self.permission_policy), name="youtube"),
        ]  # fmt: skip


register_snippet(VideoViewSet)


@hooks.register("register_log_actions")
def video_log_actions(actions: Any) -> None:
    """History entries for pipeline actions (FR-003: every admin mutation is audit-logged)."""
    actions.register_action("videos.retry", "Processing restarted", "Processing restarted")
    actions.register_action("videos.provider_switch", "Provider switched", "Provider switched")


def _failed_url() -> str:
    from django.urls import reverse

    viewset: Any = getattr(VideoAsset, "snippet_viewset")  # noqa: B009
    return reverse(viewset.get_url_name("list")) + f"?status={Status.FAILED}"


attention.register(
    key="videos",
    label="Videos that failed processing",
    icon="media",
    order=40,
    count=lambda user: VideoAsset.objects.filter(status=Status.FAILED).count(),
    allowed=lambda user: bool(user.is_active and user.has_perm("videos.change_videoasset")),
    url=_failed_url,
)


# ── Dashboard quick actions (slice 018c US4): the upload page and the YouTube form ────────────


def _video_url(name: str) -> Any:
    def url(request: Any) -> str | None:
        from django.urls import reverse

        viewset = VideoAsset.snippet_viewset  # type: ignore[attr-defined]
        if not viewset.permission_policy.user_has_permission(request.user, "add"):
            return None
        return reverse(viewset.get_url_name(name))

    return url


quick_actions.register(
    key="video-upload", label="Upload video", icon="upload", order=40, url=_video_url("add")
)
quick_actions.register(
    key="video-youtube",
    label="Add YouTube video",
    icon="media",
    order=41,
    url=_video_url("youtube"),
)
