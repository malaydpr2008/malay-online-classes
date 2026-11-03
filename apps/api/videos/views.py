"""Video API views (specs/004-video-pipeline/contracts/videos-api.md)."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import AllowAny, BasePermission
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from wagtail.log_actions import log

from accounts.policy import staff_admin_allowed
from cms.blocks.common import image_payload

from . import services, tickets
from .embed import embeddable
from .models import InvalidTransition, Status, VideoAsset
from .playable import playable
from .serializers import (
    PlayableSerializer,
    UploadTicketRequestSerializer,
    UploadTicketSerializer,
    VideoStatusSerializer,
    YouTubeVideoRequestSerializer,
    YouTubeVideoSerializer,
)
from .youtube import youtube_id


class ErrorSerializer(serializers.Serializer):
    detail = serializers.CharField()
    code = serializers.CharField()


def error(detail: str, code: str, status: int = 400) -> Response:
    return Response({"detail": detail, "code": code}, status=status)


class VideoStaffPermission(BasePermission):
    """Staff policy (active staff, TOTP, MFA used this session) + a videos model permission."""

    action = "view"

    def has_permission(self, request: Request, view: Any) -> bool:
        action = getattr(view, "video_action", self.action)
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.has_perm(f"videos.{action}_videoasset")
            and staff_admin_allowed(request._request).allowed
        )


def status_payload(video: VideoAsset) -> dict[str, Any]:
    duplicate = None
    if video.checksum_sha256:
        duplicate = (
            VideoAsset.objects.filter(checksum_sha256=video.checksum_sha256)
            .exclude(pk=video.pk)
            .order_by("created_at")
            .values_list("pk", flat=True)
            .first()
        )
    return {
        "id": video.pk,
        "status": video.status,
        "progress": video.progress,
        "error": video.error,
        "duration_seconds": video.duration_seconds,
        "poster": image_payload(video.poster, "", (480,)),
        "renditions": video.renditions,
        "duplicate_of": duplicate,
        "updated_at": video.updated_at,
    }


class UploadTicketView(APIView):
    permission_classes = [VideoStaffPermission]
    video_action = "add"

    @extend_schema(
        operation_id="videos_upload_ticket",
        tags=["videos"],
        summary="Authorise one resumable video upload (staff)",
        request=UploadTicketRequestSerializer,
        responses={201: UploadTicketSerializer, 400: ErrorSerializer},
    )
    def post(self, request: Request) -> Response:
        body = UploadTicketRequestSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        data = body.validated_data
        if data["size"] > settings.VIDEO_MAX_BYTES:
            return error("The file is larger than the 5 GB upload limit.", "too_large")
        if not (tickets.extension_allowed(data["filename"]) and tickets.type_allowed(data["type"])):
            return error("Only MP4, MOV, MKV and WebM videos can be uploaded.", "unsupported_type")
        asset_id: int | None = None
        if "asset" in request.query_params:
            video = get_object_or_404(VideoAsset, pk=request.query_params["asset"])
            if not request.user.has_perm("videos.change_videoasset"):
                return error("You cannot replace this video.", "forbidden", 403)
            asset_id = video.pk
        ticket = tickets.issue(user_id=int(request.user.pk or 0), max_bytes=data["size"],
                               asset_id=asset_id)  # fmt: skip
        return Response(
            {
                "ticket": ticket,
                "endpoint": "/uploads/",
                "chunk_size": settings.VIDEO_CHUNK_BYTES,
                "max_size": settings.VIDEO_MAX_BYTES,
                "expires_at": timezone.now() + timedelta(seconds=settings.VIDEO_UPLOAD_TTL_SECONDS),
            },
            status=201,
        )


class VideoStatusView(APIView):
    permission_classes = [VideoStaffPermission]

    @extend_schema(
        operation_id="videos_status",
        tags=["videos"],
        summary="Processing status of a video (staff; polled by the admin)",
        responses={200: VideoStatusSerializer},
    )
    def get(self, request: Request, pk: int) -> Response:
        return Response(status_payload(get_object_or_404(VideoAsset, pk=pk)))


class UploadLookupView(APIView):
    permission_classes = [VideoStaffPermission]

    @extend_schema(
        operation_id="videos_by_upload",
        tags=["videos"],
        summary="The video created from a finished upload (staff; 404 until it exists)",
        responses={200: VideoStatusSerializer},
    )
    def get(self, request: Request, upload_id: str) -> Response:
        return Response(status_payload(get_object_or_404(VideoAsset, tus_upload_id=upload_id)))


class RetryView(APIView):
    permission_classes = [VideoStaffPermission]
    video_action = "change"

    @extend_schema(
        operation_id="videos_retry",
        tags=["videos"],
        summary="Process a failed video again (or re-process a ready one)",
        request=None,
        responses={202: VideoStatusSerializer, 409: ErrorSerializer},
    )
    def post(self, request: Request, pk: int) -> Response:
        from .tasks import process

        with transaction.atomic():
            video = get_object_or_404(VideoAsset.objects.select_for_update(), pk=pk)
            if not video.original_path:
                return error("There is no uploaded file to process.", "no_original", 409)
            try:
                video.retry()
            except InvalidTransition:
                return error("This video is being processed already.", "not_retryable", 409)
            log(instance=video, action="videos.retry", user=request.user)
            transaction.on_commit(lambda: process.delay(video.pk))
        return Response(status_payload(video), status=202)


class EmbedView(APIView):
    """Public: the playable of a video used by published content (block, trailer, lesson)."""

    permission_classes = [AllowAny]

    @extend_schema(
        operation_id="videos_embed",
        tags=["videos"],
        summary="Playable video for the embed page (published content only)",
        responses={200: PlayableSerializer, 404: ErrorSerializer},
    )
    def get(self, request: Request, token: str) -> Response:
        video = VideoAsset.objects.filter(embed_token=token).first()
        data = playable(video, title=video.title) if video and embeddable(video) else None
        if data is None:
            return error("Not found.", "not_found", 404)
        response = Response(data)
        response["Cache-Control"] = "public, max-age=60"
        return response


class YouTubeVideoView(APIView):
    permission_classes = [VideoStaffPermission]
    video_action = "add"

    @extend_schema(
        operation_id="videos_add_youtube",
        tags=["videos"],
        summary="Add a YouTube video to the library (staff); ready at once",
        request=YouTubeVideoRequestSerializer,
        responses={201: YouTubeVideoSerializer, 400: ErrorSerializer},
    )
    def post(self, request: Request) -> Response:
        body = YouTubeVideoRequestSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        if youtube_id(body.validated_data["url"]) is None:
            return error(
                "Enter a YouTube video link (youtube.com/watch?v=… or youtu.be/…).",
                "invalid_youtube_url",
            )
        video = services.add_youtube(user=request.user, **body.validated_data)
        return Response(
            {"id": video.pk, "status": video.status, "youtube_id": video.youtube_id}, status=201
        )


__all__ = [
    "RetryView",
    "Status",
    "UploadLookupView",
    "UploadTicketView",
    "VideoStatusView",
    "YouTubeVideoView",
]
