"""Share tracking (slice 008 US4, data-model.md).

A ShareEvent is one anonymous share action. It deliberately has no user, IP address, user agent,
device id or URL (FR-014, DPDP data minimisation), and no `created_by`/`updated_at`: rows are
anonymous and append-only (plan, Complexity Tracking).
"""

from __future__ import annotations

from django.db import models
from django.utils import timezone


class ShareEvent(models.Model):
    class Kind(models.TextChoices):
        COURSE = "course", "Course"  # a masterclass is a course
        LESSON = "lesson", "Lesson"
        PATH = "path", "Learning path"
        QUESTION = "question", "Question"
        ARTICLE = "article", "Article"  # slice 018

    class Channel(models.TextChoices):
        WHATSAPP = "whatsapp", "WhatsApp"
        FACEBOOK = "facebook", "Facebook"
        COPY = "copy", "Copy link"
        NATIVE = "native", "Device share sheet"

    class Language(models.TextChoices):
        EN = "en", "English"
        HI = "hi", "Hindi"

    kind = models.CharField(max_length=12, choices=Kind.choices)
    key = models.UUIDField(help_text="The content's translation_key (shared by language versions)")
    channel = models.CharField(max_length=10, choices=Channel.choices)
    language = models.CharField(max_length=2, choices=Language.choices)
    campaign = models.CharField(max_length=255, help_text="utm_campaign: the locale-less path")
    created_at = models.DateTimeField(default=timezone.now, db_index=True, editable=False)

    class Meta:
        indexes = [models.Index(fields=["kind", "key"], name="sharing_event_kind_key")]
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.kind} {self.key} via {self.channel} ({self.language})"
