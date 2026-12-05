"""Public, read-only blog API (contracts/api.md). Anonymous, cached like the other CMS reads."""

from __future__ import annotations

from django.utils import translation
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.request import Request
from rest_framework.response import Response

from cms.serializers import LocaleQuerySerializer
from cms.views import PublicCmsView
from courses.views import cached, language_of

from . import api
from .serializers import (
    ArticleDetailSerializer,
    ArticleListQuerySerializer,
    ArticleListSerializer,
    BlogSerializer,
    FeedSerializer,
)

NOT_FOUND = OpenApiResponse(description="Not public (draft blog, unknown article, page or filter)")


class BlogView(PublicCmsView):
    @extend_schema(
        operation_id="blog_home",
        tags=["blog"],
        parameters=[LocaleQuerySerializer],
        responses={200: BlogSerializer, 404: NOT_FOUND},
    )
    def get(self, request: Request) -> Response:
        language = language_of(request)
        with translation.override(language):
            payload = api.blog_payload(language)
        return cached(Response(BlogSerializer(payload).data))


class ArticleListView(PublicCmsView):
    @extend_schema(
        operation_id="blog_articles",
        tags=["blog"],
        parameters=[ArticleListQuerySerializer],
        responses={200: ArticleListSerializer, 404: NOT_FOUND},
    )
    def get(self, request: Request) -> Response:
        query = ArticleListQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        data = query.validated_data
        language = str(data["locale"])
        filters = {kind: data[kind] for kind in api.FILTERS if data.get(kind)}
        with translation.override(language):
            payload = api.articles_payload(language, int(data["page"]), filters)
        return cached(Response(ArticleListSerializer(payload).data))


class ArticleDetailView(PublicCmsView):
    @extend_schema(
        operation_id="blog_article",
        tags=["blog"],
        parameters=[LocaleQuerySerializer],
        responses={200: ArticleDetailSerializer, 404: NOT_FOUND},
    )
    def get(self, request: Request, slug: str) -> Response:
        language = language_of(request)
        with translation.override(language):
            payload = api.article_payload(slug, language)
        return cached(Response(ArticleDetailSerializer(payload).data))


class FeedView(PublicCmsView):
    @extend_schema(
        operation_id="blog_feed",
        tags=["blog"],
        parameters=[LocaleQuerySerializer],
        responses={200: FeedSerializer},
    )
    def get(self, request: Request) -> Response:
        language = language_of(request)
        return cached(Response(FeedSerializer(api.feed_payload(language)).data))
