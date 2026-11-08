"""Sharing & SEO endpoints (slice 008, contracts/sharing-api.md)."""

from __future__ import annotations

from typing import Any

from django.http import Http404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import events, sitemap
from .serializers import (
    ShareEventCreateSerializer,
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


class ShareEventView(APIView):
    """Record one share (FR-013 to FR-015). Anyone may call it; nothing about them is stored."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "share"

    @extend_schema(
        operation_id="share_events_create",
        tags=["sharing"],
        request=ShareEventCreateSerializer,
        responses={204: None, 400: None, 404: None, 429: None},
    )
    def post(self, request: Request) -> Response:
        data = ShareEventCreateSerializer(data=request.data)
        if not data.is_valid():
            return Response({"code": "invalid"}, status=status.HTTP_400_BAD_REQUEST)
        values = data.validated_data
        event = events.record(values["kind"], values["key"], values["channel"], values["language"])
        if event is None:
            return Response({"code": "not_found"}, status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)
