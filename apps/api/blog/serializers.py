"""OpenAPI shapes of the blog API (specs/018-blog/contracts/api.md)."""

from __future__ import annotations

from rest_framework import serializers

from cms.serializers import (
    LANGUAGES_CHOICES,
    ArticleBodyField,
    LocaleQuerySerializer,
    NullableImageField,
    PageBodyField,
    SeoSerializer,
    TranslationLinkSerializer,
)
from courses.serializers import TocEntrySerializer

LANGUAGE_CHOICES = LANGUAGES_CHOICES  # the one `LanguageEnum` in the schema


class NamedRefSerializer(serializers.Serializer):
    slug = serializers.CharField()
    name = serializers.CharField()


class CountedRefSerializer(NamedRefSerializer):
    count = serializers.IntegerField()


class AuthorRefSerializer(NamedRefSerializer):
    photo = NullableImageField()


class AuthorPublicSerializer(AuthorRefSerializer):
    bio = serializers.CharField(allow_blank=True)


class ArticleCardSerializer(serializers.Serializer):
    key = serializers.UUIDField(help_text="Shared by the article's language versions")
    slug = serializers.CharField()
    path = serializers.CharField(help_text="Locale-free path, e.g. /blog/how-to-study")
    title = serializers.CharField()
    dek = serializers.CharField(allow_blank=True)
    cover = NullableImageField()
    category = NamedRefSerializer(allow_null=True)
    authors = AuthorRefSerializer(many=True)
    published_at = serializers.DateTimeField()
    reading_minutes = serializers.IntegerField()
    shown_language = serializers.ChoiceField(
        choices=LANGUAGE_CHOICES, help_text="The language of the version shown"
    )
    fallback = serializers.BooleanField(
        help_text="True when shown in its other language (show a language badge)"
    )
    like_count = serializers.IntegerField(
        allow_null=True, help_text="Null below the site's threshold (006 FR-002)"
    )


class BlogSerializer(serializers.Serializer):
    page_id = serializers.IntegerField(
        help_text="The Wagtail id of the page version shown (018b: Edit this page)"
    )
    title = serializers.CharField()
    intro = PageBodyField()
    featured = ArticleCardSerializer(allow_null=True)
    categories = CountedRefSerializer(many=True)
    tags = CountedRefSerializer(many=True)
    seo = SeoSerializer()
    translations = TranslationLinkSerializer(many=True)
    feed_url = serializers.CharField()


class ListFilterSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=[(k, k) for k in ("category", "tag", "author")])
    slug = serializers.CharField()
    name = serializers.CharField()
    description = serializers.CharField(required=False, allow_blank=True)
    author = AuthorPublicSerializer(required=False)
    seo = SeoSerializer()


class ArticleListSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    page = serializers.IntegerField()
    pages = serializers.IntegerField()
    results = ArticleCardSerializer(many=True)
    filter = ListFilterSerializer(allow_null=True)


class ArticleDetailSerializer(ArticleCardSerializer):
    page_id = serializers.IntegerField(
        help_text="The Wagtail id of the page version shown (018b: Edit this page)"
    )
    body = ArticleBodyField()
    toc = TocEntrySerializer(many=True)
    updated_at = serializers.DateTimeField(allow_null=True)
    tags = NamedRefSerializer(many=True)
    authors = AuthorPublicSerializer(many=True)
    allow_comments = serializers.BooleanField()
    original_language = serializers.ChoiceField(choices=LANGUAGE_CHOICES)
    translations = TranslationLinkSerializer(many=True)
    related = ArticleCardSerializer(many=True)
    seo = SeoSerializer()


class ArticleListQuerySerializer(LocaleQuerySerializer):
    page = serializers.IntegerField(min_value=1, default=1)
    category = serializers.SlugField(required=False)
    tag = serializers.SlugField(required=False)
    author = serializers.SlugField(required=False)


class FeedItemSerializer(serializers.Serializer):
    title = serializers.CharField()
    link = serializers.CharField(help_text="Locale-prefixed path, e.g. /hi/blog/padhne-ki-aadat")
    dek = serializers.CharField(allow_blank=True)
    published_at = serializers.DateTimeField()
    authors = serializers.ListField(child=serializers.CharField())
    category = serializers.CharField(allow_blank=True)


class FeedSerializer(serializers.Serializer):
    title = serializers.CharField()
    link = serializers.CharField()
    description = serializers.CharField(allow_blank=True)
    items = FeedItemSerializer(many=True)
