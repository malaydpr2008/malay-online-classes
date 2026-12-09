"""OpenAPI shapes of the courses API (contracts/courses-api.md). Payloads: courses/api.py."""

from __future__ import annotations

from rest_framework import serializers

from cms.serializers import (
    LANGUAGES_CHOICES,
    CourseAboutField,
    ImageField,
    LessonBodyField,
    LocaleQuerySerializer,
    NullableImageField,
    PageBodyField,
    TranslationLinkSerializer,
)
from videos.serializers import PlayableSerializer

from .models import ContentLanguage, Format, LessonKind, Level

SHOWN = "The language of the version shown (slice 018d: the other one when this is missing)"


class SubjectRefSerializer(serializers.Serializer):
    slug = serializers.CharField()
    name = serializers.CharField()
    colour = serializers.CharField()
    icon = serializers.CharField()


class TagRefSerializer(serializers.Serializer):
    slug = serializers.CharField()
    name = serializers.CharField()


class InstructorSerializer(serializers.Serializer):
    name = serializers.CharField()
    title = serializers.CharField(allow_blank=True)
    photo = NullableImageField()
    bio = serializers.CharField(allow_blank=True)


class DocumentRefSerializer(serializers.Serializer):
    title = serializers.CharField()
    url = serializers.CharField(help_text="Download URL (public content only)")
    extension = serializers.CharField()
    size_bytes = serializers.IntegerField()


class CourseCardSerializer(serializers.Serializer):
    key = serializers.UUIDField(help_text="Stable across renames and language versions")
    slug = serializers.CharField()
    title = serializers.CharField()
    subtitle = serializers.CharField(allow_blank=True)
    short_description = serializers.CharField()
    format = serializers.ChoiceField(choices=Format.choices)
    level = serializers.ChoiceField(choices=Level.choices)
    content_language = serializers.ChoiceField(choices=ContentLanguage.choices)
    cover = NullableImageField()
    subject = SubjectRefSerializer()
    instructors = serializers.ListField(child=serializers.CharField())
    lesson_count = serializers.IntegerField()
    total_minutes = serializers.IntegerField()
    featured = serializers.BooleanField()
    path = serializers.CharField(help_text="Locale-free path, e.g. /courses/algebra")
    fallback = serializers.BooleanField()
    content_locale = serializers.ChoiceField(choices=LANGUAGES_CHOICES, help_text=SHOWN)
    like_count = serializers.IntegerField(
        allow_null=True, help_text="Null below the site's threshold (006 FR-002)"
    )


class LessonRefSerializer(serializers.Serializer):
    key = serializers.UUIDField(help_text="Stable across renames and language versions")
    slug = serializers.CharField()
    title = serializers.CharField()
    kind = serializers.ChoiceField(choices=LessonKind.choices)
    duration_minutes = serializers.IntegerField()
    path = serializers.CharField()
    content_locale = serializers.ChoiceField(choices=LANGUAGES_CHOICES, help_text=SHOWN)
    fallback = serializers.BooleanField()


class ChapterSerializer(serializers.Serializer):
    slug = serializers.CharField()
    title = serializers.CharField()
    summary = serializers.CharField(allow_blank=True)
    content_locale = serializers.ChoiceField(choices=LANGUAGES_CHOICES, help_text=SHOWN)
    fallback = serializers.BooleanField()
    lessons = LessonRefSerializer(many=True)


class PathCardSerializer(serializers.Serializer):
    key = serializers.UUIDField(help_text="Stable across renames and language versions")
    slug = serializers.CharField()
    title = serializers.CharField()
    description = serializers.CharField(allow_blank=True)
    cover = NullableImageField()
    level = serializers.ChoiceField(choices=Level.choices)
    course_count = serializers.IntegerField()
    estimated_hours = serializers.FloatField()
    total_minutes = serializers.IntegerField(help_text="Sum of the public courses' durations")
    path = serializers.CharField()
    fallback = serializers.BooleanField()
    content_locale = serializers.ChoiceField(choices=LANGUAGES_CHOICES, help_text=SHOWN)


class FaqEntrySerializer(serializers.Serializer):
    question = serializers.CharField()
    answer_html = serializers.CharField(help_text="Sanitised HTML")


class CourseSeoSerializer(serializers.Serializer):
    title = serializers.CharField()
    description = serializers.CharField(allow_blank=True)
    noindex = serializers.BooleanField()
    image = NullableImageField()


class TrailerSerializer(PlayableSerializer):
    embed_url = serializers.CharField(help_text="Locale-free path of the embed page (slice 004)")


class CourseDetailSerializer(CourseCardSerializer):
    page_id = serializers.IntegerField(
        help_text="The Wagtail id of the page version shown (018b: Edit this page)"
    )
    about = CourseAboutField()
    outcomes = serializers.ListField(child=serializers.CharField())
    prerequisites = serializers.ListField(child=serializers.CharField())
    audience = serializers.ListField(child=serializers.CharField())
    tags = TagRefSerializer(many=True)
    instructors_full = InstructorSerializer(many=True)
    faq = FaqEntrySerializer(many=True)
    resources = DocumentRefSerializer(many=True)
    chapters = ChapterSerializer(many=True)
    first_lesson = LessonRefSerializer(allow_null=True)
    related = CourseCardSerializer(many=True)
    paths = PathCardSerializer(many=True)
    content_updated_at = serializers.DateTimeField(allow_null=True)
    seo = CourseSeoSerializer()
    translations = TranslationLinkSerializer(many=True)
    trailer = TrailerSerializer(allow_null=True)


class LessonCourseSerializer(serializers.Serializer):
    key = serializers.UUIDField(help_text="Stable across renames and language versions")
    slug = serializers.CharField()
    title = serializers.CharField()
    format = serializers.ChoiceField(choices=Format.choices)
    path = serializers.CharField()
    fallback = serializers.BooleanField()
    content_locale = serializers.ChoiceField(choices=LANGUAGES_CHOICES, help_text=SHOWN)


class TocEntrySerializer(serializers.Serializer):
    id = serializers.CharField()
    text = serializers.CharField()
    level = serializers.IntegerField()


class LessonQuestionSerializer(serializers.Serializer):
    """A Question about the lesson's topic (slice 010, FR-021): a link, not a card."""

    key = serializers.UUIDField()
    title = serializers.CharField()
    path = serializers.CharField(help_text="Locale-free path, e.g. /answers/what-is-x")
    context = serializers.CharField(  # type: ignore[assignment]  # DRF pops fields from the class
        allow_blank=True, help_text="Subject name"
    )
    fallback = serializers.BooleanField()
    content_locale = serializers.ChoiceField(choices=LANGUAGES_CHOICES, help_text=SHOWN)


class LessonBodySerializer(serializers.Serializer):
    key = serializers.UUIDField(help_text="Stable across renames and language versions")
    slug = serializers.CharField()
    title = serializers.CharField()
    kind = serializers.ChoiceField(choices=LessonKind.choices)
    auto_complete_at = serializers.IntegerField(
        allow_null=True, help_text="Percent at which the lesson completes by itself (005 FR-007)"
    )
    duration_minutes = serializers.IntegerField()
    about_video = serializers.CharField(
        allow_blank=True,
        help_text="Plain text (YouTube's description for synced lessons); URLs may be linked",
    )
    body = LessonBodyField()
    toc = TocEntrySerializer(many=True)
    resources = DocumentRefSerializer(many=True)
    allow_comments = serializers.BooleanField()
    content_locale = serializers.ChoiceField(choices=LANGUAGES_CHOICES)
    fallback = serializers.BooleanField()
    published_at = serializers.DateTimeField(
        allow_null=True, help_text="First publication of the served page (VideoObject uploadDate)"
    )
    video = PlayableSerializer(allow_null=True, help_text="Video lessons only (slice 004)")
    related_questions = LessonQuestionSerializer(
        many=True, help_text="Up to 3; empty when none is close enough (slice 010)"
    )


class ChapterRefSerializer(serializers.Serializer):
    slug = serializers.CharField()
    title = serializers.CharField()
    content_locale = serializers.ChoiceField(choices=LANGUAGES_CHOICES, help_text=SHOWN)


class LessonDetailSerializer(serializers.Serializer):
    page_id = serializers.IntegerField(
        help_text="The Wagtail id of the page version shown (018b: Edit this page)"
    )
    course = LessonCourseSerializer()
    chapter = ChapterRefSerializer()
    lesson = LessonBodySerializer()
    prev = LessonRefSerializer(allow_null=True)
    next = LessonRefSerializer(allow_null=True)
    position = serializers.IntegerField()
    total = serializers.IntegerField()
    curriculum = ChapterSerializer(many=True)
    seo = CourseSeoSerializer()
    translations = TranslationLinkSerializer(many=True)


class MasterclassSerializer(serializers.Serializer):
    course = CourseDetailSerializer()
    lesson = LessonBodySerializer()


class CoursePathsSerializer(serializers.Serializer):
    course = serializers.CharField()
    lessons = serializers.ListField(child=serializers.CharField())
    last_published_at = serializers.DateTimeField(allow_null=True)


class FacetOptionSerializer(serializers.Serializer):
    value = serializers.CharField()
    label = serializers.CharField(  # type: ignore[assignment]  # shadows Field.label (typing only)
        help_text="Subject name; other facets: the value (the UI translates it)"
    )
    count = serializers.IntegerField(help_text="Matches with every other facet applied")


class FacetsSerializer(serializers.Serializer):
    subject = FacetOptionSerializer(many=True)
    format = FacetOptionSerializer(many=True)
    level = FacetOptionSerializer(many=True)
    language = FacetOptionSerializer(many=True)
    duration = FacetOptionSerializer(many=True)


class AppliedSerializer(serializers.Serializer):
    subject = serializers.ListField(child=serializers.CharField())
    format = serializers.ListField(child=serializers.CharField())
    level = serializers.ListField(child=serializers.CharField())
    language = serializers.ListField(child=serializers.CharField())
    duration = serializers.ListField(child=serializers.CharField())
    sort = serializers.ChoiceField(
        choices=["relevance", "recommended", "newest", "shortest", "most_watched"],
        help_text="`relevance` only with `q` (slice 010)",
    )
    q = serializers.CharField(allow_blank=True, help_text="The search words, trimmed (slice 010)")


class CatalogSerializer(serializers.Serializer):
    page_id = serializers.IntegerField(allow_null=True, help_text="The courses section page (018b)")
    count = serializers.IntegerField()
    page = serializers.IntegerField()
    next_page = serializers.IntegerField(allow_null=True)
    results = CourseCardSerializer(many=True)
    facets = FacetsSerializer()
    applied = AppliedSerializer(help_text="The recognised filters (unknown values are dropped)")


class SubjectRowSerializer(serializers.Serializer):
    subject = SubjectRefSerializer()
    courses = CourseCardSerializer(many=True)
    total = serializers.IntegerField()


class CatalogRowsSerializer(serializers.Serializer):
    featured = CourseCardSerializer(many=True)
    paths = PathCardSerializer(many=True)
    subjects = SubjectRowSerializer(many=True)


class SubjectSerializer(SubjectRefSerializer):
    short_description = serializers.CharField(allow_blank=True)
    course_count = serializers.IntegerField()
    fallback = serializers.BooleanField()
    content_locale = serializers.ChoiceField(choices=LANGUAGES_CHOICES, help_text=SHOWN)


class SubjectDetailSerializer(SubjectSerializer):
    intro = PageBodyField()
    seo = CourseSeoSerializer()
    translations = TranslationLinkSerializer(many=True)


class PathStepSerializer(serializers.Serializer):
    course = CourseCardSerializer()
    note = serializers.CharField(allow_blank=True)


class LearningPathDetailSerializer(PathCardSerializer):
    items = PathStepSerializer(many=True)
    seo = CourseSeoSerializer()
    translations = TranslationLinkSerializer(many=True)


class RedirectQuerySerializer(serializers.Serializer):
    path = serializers.CharField(max_length=500, help_text="Locale-free path, e.g. /courses/old")


class RedirectSerializer(serializers.Serializer):
    to = serializers.CharField(help_text="Locale-free current path")
    permanent = serializers.BooleanField()


__all__ = [
    "CourseCardSerializer",
    "CourseDetailSerializer",
    "CoursePathsSerializer",
    "ImageField",
    "LessonDetailSerializer",
    "LocaleQuerySerializer",
    "MasterclassSerializer",
    "PathCardSerializer",
]
