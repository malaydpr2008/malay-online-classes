"""Sharing & SEO endpoints (slice 008, contracts/sharing-api.md)."""

from __future__ import annotations

from typing import Any

from django.http import Http404
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from . import sitemap
from .serializers import (
    SitemapIndexSerializer,
    SitemapPageQuerySerializer,
    SitemapSectionEntriesSerializer,
)


class PublicView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list[Any] = []  # anonymous reads: no session or CSRF work


class SitemapIndexView(PublicView):
    @extend_schema(operation_id="seo_sitemap", responses={200: SitemapIndexSerializer})
    def get(self, request: Request) -> Response:
        return Response(SitemapIndexSerializer({"sections": sitemap.sections()}).data)


class SitemapSectionView(PublicView):
    @extend_schema(
        operation_id="seo_sitemap_section",
        parameters=[SitemapPageQuerySerializer],
        responses={200: SitemapSectionEntriesSerializer},
    )
    def get(self, request: Request, section: str) -> Response:
        build = sitemap.SECTIONS.get(section)
        if build is None:
            raise Http404
        query = SitemapPageQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        entries = sitemap.page_of(build(), query.validated_data["page"])
        if entries is None:
            raise Http404
        return Response(SitemapSectionEntriesSerializer({"entries": entries}).data)
