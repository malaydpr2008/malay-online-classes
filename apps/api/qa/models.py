"""Video Q&A (specs/007-video-qa/data-model.md, docs/02-course-structure.md § 7).

Pages: AnswersIndexPage → QuestionPage (research R2). A QuestionSuggestion is a learner's private
question; publishing a Question made from it marks it answered (research R6).
"""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinLengthValidator
from django.db import models
from django.http import HttpRequest
from django.utils.http import urlencode
from modelcluster.fields import ParentalKey
from wagtail.admin.forms import WagtailAdminPageForm
from wagtail.admin.panels import FieldPanel, InlinePanel, MultiFieldPanel
from wagtail.fields import StreamField
from wagtail.models import Orderable, Page
from wagtail_headless_preview.models import HeadlessPreviewMixin
from wagtail_localize.fields import SynchronizedField

from cms.blocks import LessonBodyBlock, PageBodyBlock
from cms.paths import DEFAULT_LANGUAGE
from core.models import TimeStampedModel
from core.slugs import SlugFromTitleMixin
from courses.models import Subject, Tag, ascii_slug_error, unready_reason

TITLE_MIN = 10
TITLE_MAX = 150
TEXT_MAX = 1500


class QaPageBase(HeadlessPreviewMixin, Page):
    """Preview through the website, like the course pages."""

    class Meta:
        abstract = True

    def get_preview_url(self, request: HttpRequest, token: str) -> str:
        language = self.locale.language_code if self.locale_id else DEFAULT_LANGUAGE
        prefix = "" if language == DEFAULT_LANGUAGE else f"/{language}"
        query = urlencode({"content_type": self.get_content_type_str(), "token": token})
        return f"{prefix}/cms-preview?{query}"


class AnswersIndexPage(QaPageBase):
    """The single parent of every Question; it *is* the /answers route (research R2)."""

    page_description = (
        "The answers section (/answers): lists the answered Questions. One per language."
    )

    intro = StreamField(PageBodyBlock(), blank=True, help_text="Optional blocks above the list")

    parent_page_types = ["cms.HomePage"]
    subpage_types = ["qa.QuestionPage"]
    max_count = 2  # one per language
    content_panels = [*Page.content_panels, FieldPanel("intro")]

    class Meta:
        verbose_name = "Answers section"

    def clean(self) -> None:
        super().clean()
        if self.slug != "answers":
            raise ValidationError({"slug": "The answers section's slug must be “answers”."})


class QuestionPageForm(SlugFromTitleMixin, WagtailAdminPageForm):
    def clean(self) -> dict[str, Any]:
        cleaned = super().clean()
        error = ascii_slug_error(cleaned.get("slug") or "")
        if error:
            self.add_error("slug", error)
        title = cleaned.get("title") or ""
        if title and not TITLE_MIN <= len(title) <= TITLE_MAX:
            self.add_error("title", f"Use {TITLE_MIN} to {TITLE_MAX} characters.")
        related = cleaned.get("related_page")
        if related is not None and related.specific_class.__name__ not in RELATED_TYPES:
            self.add_error("related_page", "Choose a course or a lesson.")
        if "action-publish" in self.data:
            video = cleaned.get("video")
            if video is None:
                self.add_error("video", "A video answer is needed to publish.")
            elif not video.is_playable:
                # FR-004; the public rule also hides such Questions (workflows, scheduling)
                self.add_error("video", f"This video is {unready_reason(video)}; publish later.")
        return cleaned


RELATED_TYPES = ("CoursePage", "LessonPage")


class QuestionPage(QaPageBase):
    page_description = "A learner's Question with its video answer, under Answers."
    question = models.TextField(
        max_length=TEXT_MAX, help_text="The question in a few sentences (plain text)"
    )
    video = models.ForeignKey(
        "videos.VideoAsset",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        help_text="The video answer, from the video library. Needed to publish.",
    )
    answer = StreamField(
        LessonBodyBlock(), blank=True, help_text="Optional written answer below the video"
    )
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="+")
    related_page = models.ForeignKey(
        "wagtailcore.Page",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Optional: a course or lesson to learn more",
    )
    source_suggestion = models.ForeignKey(
        "qa.QuestionSuggestion",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="The learner's suggestion this answers; publishing marks it answered",
    )
    allow_comments = models.BooleanField(default=True)

    override_translatable_fields = [
        SynchronizedField("video"),
        SynchronizedField("subject"),
        SynchronizedField("related_page"),
        SynchronizedField("source_suggestion"),
    ]

    parent_page_types = ["qa.AnswersIndexPage"]
    subpage_types: list[str] = []
    base_form_class = QuestionPageForm

    content_panels = [
        *Page.content_panels,
        FieldPanel("question"),
        FieldPanel("video"),
        FieldPanel("answer"),
        MultiFieldPanel(
            [
                FieldPanel("subject"),
                InlinePanel("question_tags", label="Tags"),
                FieldPanel("related_page"),
            ],
            heading="Topic",
        ),
        FieldPanel("source_suggestion", read_only=True),
    ]
    settings_panels = [*Page.settings_panels, FieldPanel("allow_comments")]

    class Meta:
        verbose_name = "Question"


class QuestionTag(Orderable):
    page = ParentalKey(QuestionPage, on_delete=models.CASCADE, related_name="question_tags")
    tag = models.ForeignKey(Tag, on_delete=models.CASCADE, related_name="+")

    panels = [FieldPanel("tag")]


class QuestionSuggestion(TimeStampedModel):
    class Status(models.TextChoices):
        NEW = "new", "New"
        ACCEPTED = "accepted", "Accepted"
        ANSWERED = "answered", "Answered"
        DECLINED = "declined", "Declined"
        WITHDRAWN = "withdrawn", "Withdrawn"

    class DeclineReason(models.TextChoices):
        DUPLICATE = "duplicate", "Already answered"
        OUT_OF_SCOPE = "out_of_scope", "Outside what we teach"
        UNCLEAR = "unclear", "Not clear enough"
        OTHER = "other", "Other"

    class Language(models.TextChoices):
        EN = "en", "English"
        HI = "hi", "Hindi"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="question_suggestions"
    )
    title = models.CharField(max_length=TITLE_MAX, validators=[MinLengthValidator(TITLE_MIN)])
    details = models.TextField(max_length=TEXT_MAX, blank=True)
    subject = models.ForeignKey(
        Subject, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    language = models.CharField(max_length=2, choices=Language.choices, default=Language.EN)
    credit_consent = models.BooleanField(default=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.NEW)
    decline_reason = models.CharField(
        max_length=12, choices=DeclineReason.choices, blank=True, default=""
    )
    staff_note = models.CharField(max_length=500, blank=True, default="")
    question = models.ForeignKey(
        QuestionPage, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    flagged_words = models.JSONField(default=list, blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    notified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"], name="qa_suggestion_queue"),
            models.Index(fields=["user", "-created_at"], name="qa_suggestion_user"),
        ]
        permissions = [("review_suggestion", "Can review suggested questions")]

    def __str__(self) -> str:
        return self.title
