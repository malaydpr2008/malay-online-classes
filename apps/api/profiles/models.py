"""Member profile questions and answers (slice 019, data-model.md).

The questions are data the owner edits in the workspace (Settings → Profile questions): English
and Hindi wording, choices kept by a stable key so rewording never changes an answer. Every
question is optional (owner D6). Answers belong to the account: exported with it and deleted with
it (CASCADE).
"""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.contrib.postgres.indexes import GinIndex
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from modelcluster.fields import ParentalKey
from modelcluster.models import ClusterableModel
from wagtail.models import Orderable


def _pick(en: str, hi: str, language: str) -> str:
    """The reader's wording; a blank Hindi falls back to English (FR-013, ADR-0017)."""
    return hi if language == "hi" and hi.strip() else en


class ProfileQuestion(ClusterableModel):
    class Kind(models.TextChoices):
        TEXT = "text", "Short text"
        CHOICE = "choice", "One choice"
        MULTI = "multi", "Several choices"
        SUBJECTS = "subjects", "Subjects (several, from the site's Subjects)"

    key = models.SlugField(
        max_length=64, unique=True, help_text="Never shown; can't be changed once created"
    )
    kind = models.CharField(max_length=16, choices=Kind.choices, default=Kind.TEXT)
    label_en = models.CharField("question (English)", max_length=120)
    label_hi = models.CharField(
        "question (Hindi)", max_length=120, blank=True, help_text="Empty: English is shown"
    )
    hint_en = models.CharField("hint (English)", max_length=200, blank=True)
    hint_hi = models.CharField("hint (Hindi)", max_length=200, blank=True)
    max_length = models.PositiveSmallIntegerField(
        default=120,
        validators=[MinValueValidator(1), MaxValueValidator(300)],
        help_text="Short text only: the longest answer allowed (up to 300)",
    )
    shown_if = models.ForeignKey(
        "ProfileChoice",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Show this question only when the member picked this choice",
    )
    sort_order = models.IntegerField(default=0)
    archived = models.BooleanField(
        default=False, help_text="Hidden from members; past answers are kept"
    )

    class Meta:
        ordering = ["sort_order", "pk"]
        verbose_name = "profile question"

    def __str__(self) -> str:
        return self.label_en

    def label(self, language: str) -> str:
        return _pick(self.label_en, self.label_hi, language)

    def hint(self, language: str) -> str:
        return _pick(self.hint_en, self.hint_hi, language)

    @property
    def has_choices(self) -> bool:
        return self.kind != self.Kind.TEXT


class ProfileChoice(Orderable):
    question = ParentalKey(ProfileQuestion, on_delete=models.CASCADE, related_name="choices")
    key = models.SlugField(max_length=64, help_text="Never shown; can't be changed once created")
    label_en = models.CharField("choice (English)", max_length=80)
    label_hi = models.CharField("choice (Hindi)", max_length=80, blank=True)
    archived = models.BooleanField(
        default=False, help_text="No longer offered; past answers still show"
    )

    class Meta(Orderable.Meta):
        constraints = [
            models.UniqueConstraint(
                fields=["question", "key"], name="profiles_choice_key_per_question"
            )
        ]

    def __str__(self) -> str:
        return f"{self.question.label_en}: {self.label_en}" if self.question_id else self.label_en

    def label(self, language: str) -> str:
        return _pick(self.label_en, self.label_hi, language)


class ProfileAnswer(models.Model):
    """One member's answer to one question: text, or the keys of the chosen choices (Subjects:
    their `translation_key`, so the English and Hindi Subject are one choice). An empty answer has
    no row."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile_answers"
    )
    question = models.ForeignKey(ProfileQuestion, on_delete=models.PROTECT, related_name="answers")
    text = models.CharField(max_length=300, blank=True)
    choices = ArrayField(models.CharField(max_length=64), blank=True, default=list)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "question"], name="profiles_answer_one_per_question"
            )
        ]
        indexes = [
            GinIndex(fields=["choices"], name="profiles_answer_choices_gin"),
            models.Index(fields=["question", "user"], name="profiles_answer_question_user"),
        ]

    def __str__(self) -> str:
        return f"answer #{self.pk}"  # never the text: it is the member's own data

    def value(self) -> Any:
        return self.text if self.question.kind == ProfileQuestion.Kind.TEXT else list(self.choices)
