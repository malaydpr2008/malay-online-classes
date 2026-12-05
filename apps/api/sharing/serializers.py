from __future__ import annotations

from rest_framework import serializers

from .models import ShareEvent


class ShareEventCreateSerializer(serializers.Serializer):
    """One share (slice 008 US4): what was shared, how, in which language. No personal data."""

    kind = serializers.ChoiceField(choices=ShareEvent.Kind.choices)
    key = serializers.UUIDField(help_text="The content's `key` (translation_key)")
    channel = serializers.ChoiceField(choices=ShareEvent.Channel.choices)
    language = serializers.ChoiceField(choices=ShareEvent.Language.choices)


class SitemapSectionSerializer(serializers.Serializer):
    name = serializers.ChoiceField(
        choices=["pages", "courses", "lessons", "paths", "subjects", "questions", "blog"]
    )  # SitemapSectionNameEnum
    lastmod = serializers.DateTimeField(allow_null=True)
    pages = serializers.IntegerField(help_text="Number of files: /sitemaps/{name}-{n}.xml past 1")


class SitemapIndexSerializer(serializers.Serializer):
    sections = SitemapSectionSerializer(many=True)


class SitemapEntrySerializer(serializers.Serializer):
    path = serializers.CharField(help_text="Locale-less path, e.g. /courses/algebra-basics")
    lastmod = serializers.DateTimeField(allow_null=True)
    locales = serializers.ListField(child=serializers.ChoiceField(choices=["en", "hi"]))


class SitemapSectionEntriesSerializer(serializers.Serializer):
    entries = SitemapEntrySerializer(many=True)


class SitemapPageQuerySerializer(serializers.Serializer):
    page = serializers.IntegerField(min_value=1, default=1)
