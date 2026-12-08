"""Search API shapes (contracts/search-api.md)."""

from __future__ import annotations

from rest_framework import serializers

from cms.serializers import LANGUAGES_CHOICES, LocaleQuerySerializer, NullableImageField

from .models import Kind


class SearchQuerySerializer(LocaleQuerySerializer):
    q = serializers.CharField(
        max_length=1000, trim_whitespace=True, help_text="Cut to 200 characters"
    )


class SearchPageQuerySerializer(SearchQuerySerializer):
    page = serializers.IntegerField(min_value=1, default=1)


class SearchResultSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=Kind.choices)
    key = serializers.UUIDField(help_text="Stable across renames and language versions")
    title = serializers.CharField()
    context = serializers.CharField(  # type: ignore[assignment]  # DRF pops fields from the class
        allow_blank=True, help_text="Lesson: course title; Question/course: subject; path: summary"
    )
    path = serializers.CharField(help_text="Locale-free path, e.g. /courses/algebra/intro")
    thumbnail = NullableImageField()
    fallback = serializers.BooleanField(
        help_text="Shown in its original language: not written in the reader's"
    )
    content_locale = serializers.ChoiceField(
        choices=LANGUAGES_CHOICES, help_text="The language the title is shown in (slice 018d)"
    )
    lesson_count = serializers.IntegerField(allow_null=True, help_text="Courses; paths: courses")
    minutes = serializers.IntegerField(allow_null=True)


class SearchGroupSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=Kind.choices)
    total = serializers.IntegerField(help_text="Matches found (at most 50)")
    results = SearchResultSerializer(many=True)


class SearchPreviewSerializer(serializers.Serializer):
    query = serializers.CharField()
    semantic = serializers.BooleanField(help_text="False: meaning matching was skipped (FR-004)")
    groups = SearchGroupSerializer(many=True)


class SearchPageSerializer(serializers.Serializer):
    query = serializers.CharField()
    semantic = serializers.BooleanField()
    kind = serializers.ChoiceField(choices=Kind.choices)
    count = serializers.IntegerField()
    next = serializers.IntegerField(allow_null=True, help_text="Next page number")
    results = SearchResultSerializer(many=True)


class SearchErrorSerializer(serializers.Serializer):
    code = serializers.ChoiceField(choices=["query_too_short"])
