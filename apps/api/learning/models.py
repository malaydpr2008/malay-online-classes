"""A learner's own records (specs/005-learner-progress/data-model.md). Personal data: exported and
purged with the account (FR-027); no other learner or staff view reads them individually."""

from __future__ import annotations

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.db.models import Q

from core.models import TimeStampedModel


class LessonProgress(TimeStampedModel):
    """One learner + one lesson, shared by the lesson's language versions (FK to the English page).

    The course is derived from the lesson's tree path, so moves need no sync (research R3).
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="lesson_progress"
    )
    lesson = models.ForeignKey(
        "courses.LessonPage", on_delete=models.CASCADE, related_name="progress"
    )
    position = models.PositiveIntegerField(
        default=0, help_text="Video: seconds. Article: reading depth 0-100. Follows the last report"
    )
    percent = models.PositiveSmallIntegerField(
        default=0, help_text="Only rises; undoing completion resets it (FR-004)"
    )
    completed_at = models.DateTimeField(null=True, blank=True)
    last_touched_at = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "lesson"], name="learning_progress_one_per_lesson"
            ),
            models.CheckConstraint(
                condition=Q(percent__gte=0) & Q(percent__lte=100),
                name="learning_progress_percent_range",
            ),
        ]
        indexes = [models.Index(fields=["user", "-last_touched_at"], name="learning_recent_idx")]
        verbose_name_plural = "lesson progress"

    def __str__(self) -> str:
        return f"{self.user_id} · {self.lesson_id} · {self.percent}%"


class Bookmark(models.Model):
    """One learner + one saved piece of content (docs/03: any content; courses and lessons now)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookmarks"
    )
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveBigIntegerField(help_text="The English source page")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "content_type", "object_id"], name="learning_bookmark_once"
            )
        ]
        indexes = [
            models.Index(fields=["user", "-created_at"], name="learning_bookmark_recent_idx")
        ]

    def __str__(self) -> str:
        return f"{self.user_id} · {self.content_type_id} · {self.object_id}"
