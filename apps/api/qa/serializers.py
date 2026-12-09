"""OpenAPI shapes of the Q&A API (contracts/qa-api.md). Payloads: qa/selectors.py."""

from __future__ import annotations

from rest_framework import serializers

from cms.serializers import (
    LANGUAGES_CHOICES,
    LessonBodyField,
    LocaleQuerySerializer,
    NullableImageField,
    TranslationLinkSerializer,
)
from courses.serializers import (
    SHOWN,
    CourseCardSerializer,
    CourseSeoSerializer,
    LessonRefSerializer,
    SubjectRefSerializer,
    TagRefSerializer,
)
from videos.serializers import PlayableSerializer

from .models import TEXT_MAX, TITLE_MAX, TITLE_MIN, QuestionSuggestion
from .selectors import Q_MAX, SIMILAR_MIN_WORDS


class QuestionCardSerializer(serializers.Serializer):
    key = serializers.UUIDField(help_text="Stable across renames and language versions")
    slug = serializers.CharField()
    title = serializers.CharField()
    subject = SubjectRefSerializer()
    tags = TagRefSerializer(many=True)
    thumbnail = NullableImageField(allow_null=True, help_text="The video's poster")
    duration_seconds = serializers.FloatField(allow_null=True)
    published_at = serializers.DateTimeField()
    like_count = serializers.IntegerField(
        allow_null=True, help_text="Null below the site's threshold (006 FR-002)"
    )
    path = serializers.CharField(help_text="Locale-free path, e.g. /answers/what-is-a-fraction")
    fallback = serializers.BooleanField()
    content_locale = serializers.ChoiceField(choices=LANGUAGES_CHOICES, help_text=SHOWN)


class RelatedContentSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=["course", "lesson"])
    course = CourseCardSerializer()
    lesson = LessonRefSerializer(allow_null=True)


class QuestionDetailSerializer(QuestionCardSerializer):
    page_id = serializers.IntegerField(
        help_text="The Wagtail id of the page version shown (018b: Edit this page)"
    )
    question = serializers.CharField()
    video = PlayableSerializer()
    answer = LessonBodyField(help_text="Written answer (lesson block set); may be empty")
    related_content = RelatedContentSerializer(allow_null=True)
    related = QuestionCardSerializer(many=True)
    asked_by = serializers.CharField(
        allow_null=True, help_text="'Priya S.', only with the learner's consent (007 R8)"
    )
    allow_comments = serializers.BooleanField()
    seo = CourseSeoSerializer()
    translations = TranslationLinkSerializer(many=True)


class QaFacetOptionSerializer(serializers.Serializer):
    value = serializers.CharField(help_text="Slug")
    label = serializers.CharField()  # type: ignore[assignment]  # shadows Field.label (typing only)
    count = serializers.IntegerField()


class QaFacetsSerializer(serializers.Serializer):
    subjects = QaFacetOptionSerializer(many=True)
    tags = QaFacetOptionSerializer(many=True)


class QuestionListSerializer(serializers.Serializer):
    page_id = serializers.IntegerField(allow_null=True, help_text="The Answers section page (018b)")
    count = serializers.IntegerField()
    next_page = serializers.IntegerField(allow_null=True)
    results = QuestionCardSerializer(many=True)
    facets = QaFacetsSerializer()


class QuestionListQuerySerializer(LocaleQuerySerializer):
    subject = serializers.CharField(required=False, help_text="Subject slug")
    tag = serializers.CharField(required=False, help_text="Tag slug")
    sort = serializers.ChoiceField(choices=["newest", "liked"], required=False)
    q = serializers.CharField(required=False, max_length=Q_MAX, help_text="Words to search for")
    page = serializers.IntegerField(required=False, min_value=1, help_text="1-based; 12 per page")
    through_page = serializers.BooleanField(
        required=False, help_text="Return pages 1 to `page` (max 10)"
    )


class SimilarRequestSerializer(serializers.Serializer):
    """A draft question (slice 010 US4). Never stored, logged or cached (FR-018)."""

    text = serializers.CharField(max_length=1000, help_text="Title and details as typed; 3+ words")
    locale = serializers.ChoiceField(choices=LANGUAGES_CHOICES, default="en")

    def validate_text(self, value: str) -> str:
        if len(value.split()) < SIMILAR_MIN_WORDS:
            raise serializers.ValidationError("too_short")
        return value


class SimilarQuestionsSerializer(serializers.Serializer):
    results = QuestionCardSerializer(many=True)


class SubjectChoiceSerializer(serializers.Serializer):
    value = serializers.CharField(help_text="Subject slug")
    label = serializers.CharField()  # type: ignore[assignment]  # shadows Field.label (typing only)


# ── Suggestions ─────────────────────────────────────────────────────────────────────────────


class SuggestionQuestionSerializer(serializers.Serializer):
    slug = serializers.CharField()
    title = serializers.CharField()
    path = serializers.CharField()


class SuggestionSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    title = serializers.CharField()
    details = serializers.CharField(allow_blank=True)
    subject = SubjectRefSerializer(allow_null=True)
    status = serializers.ChoiceField(choices=QuestionSuggestion.Status.choices)
    decline_reason = serializers.ChoiceField(
        choices=QuestionSuggestion.DeclineReason.choices, allow_null=True
    )
    staff_note = serializers.CharField(allow_null=True)
    question = SuggestionQuestionSerializer(
        allow_null=True, help_text="The answer, or an existing answer named when declining"
    )
    credit_consent = serializers.BooleanField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class SuggestionPageSerializer(serializers.Serializer):
    next = serializers.CharField(allow_null=True, help_text="Cursor for the next page")
    results = SuggestionSerializer(many=True)
    subjects = SubjectChoiceSerializer(many=True, help_text="Choices for the form's subject")
    your_name = serializers.CharField(
        allow_null=True, help_text="How a credit would show the viewer, e.g. 'Priya S.'"
    )


class SuggestionCreateSerializer(serializers.Serializer):
    title = serializers.CharField(min_length=TITLE_MIN, max_length=TITLE_MAX)
    details = serializers.CharField(max_length=TEXT_MAX, required=False, allow_blank=True)
    subject = serializers.CharField(required=False, allow_blank=True, help_text="Subject slug")
    credit_consent = serializers.BooleanField(required=False, default=False)


class SuggestionUpdateSerializer(serializers.Serializer):
    credit_consent = serializers.BooleanField()


class SuggestionListQuerySerializer(LocaleQuerySerializer):
    cursor = serializers.CharField(required=False)


class QaErrorSerializer(serializers.Serializer):
    code = serializers.CharField()
    detail = serializers.CharField()
