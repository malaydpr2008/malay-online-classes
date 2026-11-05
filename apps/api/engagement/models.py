"""Likes, comments and reports (specs/006-engagement/data-model.md). Content is addressed by
`(content_type, object_id)` pointing at the English source page, so language versions share them."""

from __future__ import annotations

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.db.models import F, Q

from core.models import TimeStampedModel

MAX_TEXT = 2000
MAX_NOTE = 300


class Like(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, related_name="+")
    object_id = models.PositiveBigIntegerField(help_text="The English source page")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "content_type", "object_id"], name="engagement_like_one_per_user"
            )
        ]
        indexes = [models.Index(fields=["content_type", "object_id"], name="engagement_like_idx")]

    def __str__(self) -> str:
        return f"{self.user_id} ♥ {self.content_type_id}:{self.object_id}"


class Comment(TimeStampedModel):
    class State(models.TextChoices):
        VISIBLE = "visible", "Visible"
        HELD = "held", "Awaiting review"
        HIDDEN = "hidden", "Hidden by a moderator"
        DELETED = "deleted", "Deleted"

    class HeldReason(models.TextChoices):
        NONE = "", "None"
        PROFANITY = "profanity", "Listed word"
        NEW_ACCOUNT = "new_account", "New account"

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, related_name="+")
    object_id = models.PositiveBigIntegerField(help_text="The English source page")
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.CASCADE, related_name="replies"
    )
    text = models.TextField(max_length=MAX_TEXT, blank=True)
    state = models.CharField(max_length=10, choices=State.choices, default=State.VISIBLE)
    held_reason = models.CharField(
        max_length=12, choices=HeldReason.choices, blank=True, default=HeldReason.NONE
    )
    flagged_words = models.JSONField(default=list, blank=True)
    is_pinned = models.BooleanField(default=False)
    is_instructor_answer = models.BooleanField(default=False)
    edited_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    notified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        permissions = [("moderate_comment", "Can moderate comments")]
        constraints = [
            models.UniqueConstraint(
                fields=["content_type", "object_id"],
                condition=Q(is_pinned=True),
                name="engagement_one_pin_per_content",
            ),
            models.CheckConstraint(
                condition=Q(is_pinned=False) | (Q(parent__isnull=True) & Q(state="visible")),
                name="engagement_pin_is_visible_top_level",
            ),
            models.CheckConstraint(
                condition=~Q(text="") | Q(state="deleted"),
                name="engagement_only_deleted_is_empty",
            ),
        ]
        indexes = [
            models.Index(
                F("content_type"),
                F("object_id"),
                F("created_at").desc(),
                F("id").desc(),
                condition=Q(parent__isnull=True),
                name="engagement_thread_list_idx",
            ),
            models.Index(fields=["parent", "created_at", "id"], name="engagement_replies_idx"),
            models.Index(F("author"), F("created_at").desc(), name="engagement_author_idx"),
            models.Index(
                fields=["created_at"], condition=Q(state="held"), name="engagement_held_idx"
            ),
        ]

    def __str__(self) -> str:
        return f"Comment {self.pk}"  # also the audit log's label: never the text (research R15)


class CommentForReview(Comment):
    """The admin queue's view of a comment (research R8)."""

    class Meta:
        proxy = True
        verbose_name = "comment to review"
        verbose_name_plural = "comments to review"


class Report(models.Model):
    class Reason(models.TextChoices):
        SPAM = "spam", "Spam"
        ABUSE = "abuse", "Abuse or harassment"
        INAPPROPRIATE = "inappropriate", "Inappropriate for learners"
        OTHER = "other", "Something else"

    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, related_name="reports")
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+"
    )
    reason = models.CharField(max_length=14, choices=Reason.choices)
    note = models.CharField(max_length=MAX_NOTE, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["comment", "reporter"], name="engagement_report_one_per_user"
            )
        ]
        indexes = [
            models.Index(
                fields=["comment"], condition=Q(closed_at__isnull=True), name="engagement_open_idx"
            )
        ]

    def __str__(self) -> str:
        return f"{self.comment_id} · {self.reason}"
