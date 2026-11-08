"""YouTube playlist sync (slice 007a): links, synced items, runs and problems (data-model.md)."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q

from core.models import TimeStampedModel

PLAYLIST_ID = RegexValidator(r"^[A-Za-z0-9_-]{10,64}$", "Not a YouTube playlist id.")


class Outcome(models.TextChoices):
    NEVER = "never", "Never synced"
    OK = "ok", "OK"
    ERROR = "error", "Error"
    SKIPPED = "skipped", "Skipped"


class PlaylistLink(TimeStampedModel):
    """A YouTube playlist joined to one series course (with a landing chapter) or one chapter."""

    playlist_id = models.CharField(max_length=64, unique=True, validators=[PLAYLIST_ID])
    title = models.CharField(max_length=200, blank=True, default="")
    course = models.ForeignKey(
        "courses.CoursePage", null=True, blank=True, on_delete=models.CASCADE, related_name="+"
    )
    chapter = models.ForeignKey(
        "courses.ChapterPage", null=True, blank=True, on_delete=models.CASCADE, related_name="+"
    )
    landing_chapter = models.ForeignKey(
        "courses.ChapterPage", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    linked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="+",
    )  # fmt: skip
    last_synced_at = models.DateTimeField(null=True, blank=True)
    last_manual_at = models.DateTimeField(null=True, blank=True)
    last_outcome = models.CharField(max_length=8, choices=Outcome.choices, default=Outcome.NEVER)
    last_summary = models.JSONField(default=dict, blank=True)
    last_error = models.TextField(blank=True, default="")

    class Meta:
        verbose_name = "YouTube playlist link"
        constraints = [
            models.CheckConstraint(
                condition=(Q(course__isnull=False) & Q(chapter__isnull=True))
                | (Q(course__isnull=True) & Q(chapter__isnull=False)),
                name="ytsync_link_course_xor_chapter",
            )
        ]

    def __str__(self) -> str:
        return self.title or self.playlist_id

    @property
    def target(self) -> Any:  # a CoursePage or ChapterPage
        return self.course or self.chapter

    @property
    def target_course(self) -> Any:  # the CoursePage
        if self.course_id:
            return self.course
        return self.chapter.get_parent().specific if self.chapter else None


class ItemState(models.TextChoices):
    PRESENT = "present", "In the playlist"
    LEFT = "left", "Left the playlist"
    KEPT = "kept", "Kept on the website"
    DELETED_ON_SITE = "deleted_on_site", "Deleted on the website"


class SyncedItem(models.Model):
    """One playlist entry joined to its lesson and video (R5, R9)."""

    link = models.ForeignKey(PlaylistLink, on_delete=models.CASCADE, related_name="items")
    youtube_id = models.CharField(max_length=11)
    position = models.PositiveIntegerField(default=0)
    video = models.ForeignKey("videos.VideoAsset", on_delete=models.PROTECT, related_name="+")
    lesson = models.ForeignKey(
        "courses.LessonPage", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    lesson_key = models.UUIDField(null=True, blank=True)
    state = models.CharField(max_length=16, choices=ItemState.choices, default=ItemState.PRESENT)
    snapshot = models.JSONField(default=dict, blank=True)
    hi_prefilled = models.BooleanField(default=False)
    last_seen_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["link", "youtube_id"], name="ytsync_item_unique")
        ]
        indexes = [models.Index(fields=["state", "lesson_key"])]
        ordering = ["link", "position"]

    def __str__(self) -> str:
        return f"{self.link_id}:{self.youtube_id}"


class Trigger(models.TextChoices):
    DAILY = "daily", "Daily"
    MANUAL = "manual", "Sync now"
    LINK = "link", "Link check"


class SyncRun(models.Model):
    """One sync of one playlist (link null: the run-wide key or ceiling check)."""

    link = models.ForeignKey(
        PlaylistLink, null=True, blank=True, on_delete=models.CASCADE, related_name="runs"
    )
    trigger = models.CharField(max_length=8, choices=Trigger.choices)
    triggered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="+",
    )  # fmt: skip
    started_at = models.DateTimeField(auto_now_add=True, db_index=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    units = models.PositiveIntegerField(default=0)
    summary = models.JSONField(default=dict, blank=True)
    outcome = models.CharField(max_length=8, choices=Outcome.choices, default=Outcome.OK)
    error = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-started_at"]

    def __str__(self) -> str:
        return f"run {self.pk} ({self.outcome})"


class ProblemKind(models.TextChoices):
    UNAVAILABLE = "unavailable", "Video unavailable on YouTube"
    LEFT_PLAYLIST = "left_playlist", "Video left the playlist"
    PLAYLIST_UNREADABLE = "playlist_unreadable", "Playlist can't be read"
    KEY_REJECTED = "key_rejected", "API key rejected"
    CEILING_REACHED = "ceiling_reached", "Daily limit reached"
    YOUTUBE_OUTAGE = "youtube_outage", "YouTube not answering"
    HINDI_UNREADABLE = "hindi_unreadable", "Hindi translations not readable"


SILENT_PROBLEMS = {ProblemKind.HINDI_UNREADABLE}
ADMIN_PROBLEMS = {ProblemKind.KEY_REJECTED, ProblemKind.CEILING_REACHED}


class SyncProblem(models.Model):
    """An open problem, so each one is emailed once (R13)."""

    link = models.ForeignKey(
        PlaylistLink, null=True, blank=True, on_delete=models.CASCADE, related_name="problems"
    )
    item = models.ForeignKey(
        SyncedItem, null=True, blank=True, on_delete=models.CASCADE, related_name="problems"
    )
    kind = models.CharField(max_length=20, choices=ProblemKind.choices)
    detail = models.CharField(max_length=200, blank=True, default="")
    opened_at = models.DateTimeField(auto_now_add=True)
    alerted_at = models.DateTimeField(null=True, blank=True)
    cleared_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["link", "item", "kind"],
                condition=Q(cleared_at__isnull=True),
                nulls_distinct=False,
                name="ytsync_one_open_problem",
            )
        ]

    def __str__(self) -> str:
        return f"{self.kind} (link {self.link_id}, item {self.item_id})"
