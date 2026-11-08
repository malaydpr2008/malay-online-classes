"""Video library (slice 004, specs/004-video-pipeline/data-model.md).

One `VideoAsset` is one video, reused by lessons, trailers and video blocks. It is language-neutral:
what a Visitor reads in a language (markers, captions, transcript) belongs to the content using it.
"""

from __future__ import annotations

import secrets
from typing import Any

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from core.models import TimeStampedModel


class Provider(models.TextChoices):
    SELF = "self", "Self-hosted"
    YOUTUBE = "youtube", "YouTube"
    BUNNY = "bunny", "Bunny Stream (reserved)"  # ADR-0002; not offered in forms yet


class Status(models.TextChoices):
    UPLOADED = "uploaded", "Uploaded"
    PROCESSING = "processing", "Processing"
    READY = "ready", "Ready"
    FAILED = "failed", "Failed"


class InvalidTransition(Exception):
    """A pipeline state change that the state machine does not allow."""


def new_token(nbytes: int = 12) -> str:
    return secrets.token_urlsafe(nbytes)


class VideoAsset(TimeStampedModel):
    title = models.CharField(max_length=200)
    provider = models.CharField(max_length=10, choices=Provider.choices, default=Provider.SELF)
    youtube_id = models.CharField(max_length=11, blank=True, default="")
    # False while YouTube reports the video deleted, private, unembeddable or blocked (007a R4)
    youtube_available = models.BooleanField(default=True)
    embed_token = models.CharField(max_length=24, unique=True, default=new_token, editable=False)

    status = models.CharField(max_length=12, choices=Status.choices, default=Status.UPLOADED)
    progress = models.PositiveSmallIntegerField(default=0)
    error = models.TextField(blank=True, default="")
    attempts = models.PositiveSmallIntegerField(default=0)
    heartbeat_at = models.DateTimeField(null=True, blank=True)
    ready_at = models.DateTimeField(null=True, blank=True)

    duration_seconds = models.FloatField(null=True, blank=True)
    width = models.PositiveIntegerField(null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)
    has_audio = models.BooleanField(default=True)

    poster = models.ForeignKey(
        "wagtailimages.Image", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    poster_is_custom = models.BooleanField(default=False)
    stream_path = models.CharField(max_length=64, blank=True, default="")
    renditions = models.JSONField(default=list, blank=True)
    thumbnails_path = models.CharField(max_length=120, blank=True, default="")

    original_path = models.CharField(max_length=300, blank=True, default="")
    original_name = models.CharField(max_length=255, blank=True, default="")
    size_bytes = models.BigIntegerField(null=True, blank=True)
    checksum_sha256 = models.CharField(max_length=64, blank=True, default="", db_index=True)
    tus_upload_id = models.CharField(max_length=64, null=True, blank=True, unique=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    class Meta:
        verbose_name = "video"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status"]), models.Index(fields=["provider"])]
        constraints = [
            models.CheckConstraint(condition=Q(progress__lte=100), name="video_progress_lte_100"),
            models.CheckConstraint(
                condition=~Q(provider=Provider.YOUTUBE) | ~Q(youtube_id=""),
                name="video_youtube_needs_id",
            ),
            models.CheckConstraint(
                condition=Q(youtube_id="") | Q(duration_seconds__isnull=False),
                name="video_youtube_needs_duration",
            ),
        ]

    def __str__(self) -> str:
        return self.title

    # ---- derived ---------------------------------------------------------------------------
    @property
    def available_providers(self) -> set[str]:
        available: set[str] = set()
        if self.stream_path:  # a finished HLS output exists (kept live while re-processing)
            available.add(Provider.SELF)
        if self.youtube_id and self.youtube_available:
            available.add(Provider.YOUTUBE)
        return available

    @property
    def is_playable(self) -> bool:
        return self.provider in self.available_providers

    @property
    def aspect_ratio(self) -> float:
        if self.width and self.height:
            return self.width / self.height
        return 16 / 9

    # ---- state machine (self-hosted pipeline, research R4) ----------------------------------
    def _save(self, *fields: str) -> None:
        self.save(update_fields=[*fields, "updated_at"])

    def start_processing(self) -> None:
        if self.status not in (Status.UPLOADED, Status.PROCESSING, Status.READY):
            raise InvalidTransition(f"cannot process a {self.status} video")
        self.status = Status.PROCESSING
        self.progress = 0
        self.error = ""
        self.attempts += 1
        self.heartbeat_at = timezone.now()
        self._save("status", "progress", "error", "attempts", "heartbeat_at")

    def beat(self, progress: int) -> None:
        self.progress = max(0, min(99, progress))
        self.heartbeat_at = timezone.now()
        self._save("progress", "heartbeat_at")

    def mark_ready(
        self, *, stream_path: str, renditions: list[dict[str, Any]], **facts: Any
    ) -> None:
        if self.status != Status.PROCESSING:
            raise InvalidTransition(f"cannot finish a {self.status} video")
        for name, value in facts.items():
            setattr(self, name, value)
        self.stream_path = stream_path
        self.renditions = renditions
        self.status = Status.READY
        self.progress = 100
        self.ready_at = timezone.now()
        self.heartbeat_at = None
        self._save("stream_path", "renditions", "status", "progress", "ready_at", "heartbeat_at",
                   *facts)  # fmt: skip

    def mark_failed(self, reason: str) -> None:
        if self.status != Status.PROCESSING:
            raise InvalidTransition(f"cannot fail a {self.status} video")
        # a re-processed video that was already playable goes back to Ready (old stream stays live)
        self.status = Status.READY if self.stream_path else Status.FAILED
        self.error = reason
        self.heartbeat_at = None
        self._save("status", "error", "heartbeat_at")

    def retry(self) -> None:
        if self.status not in (Status.FAILED, Status.READY):
            raise InvalidTransition(f"cannot retry a {self.status} video")
        self.status = Status.UPLOADED
        self.error = ""
        self.attempts = 0
        self.progress = 0
        self._save("status", "error", "attempts", "progress")
