"""Search API (contracts/search-api.md): anonymous reads, throttled per client, nothing stored."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.utils import translation
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from cms.views import PublicCmsView

from . import engine
from .models import Kind
from .results import rows
from .serializers import (
    SearchErrorSerializer,
    SearchPageQuerySerializer,
    SearchPageSerializer,
    SearchPreviewSerializer,
    SearchQuerySerializer,
)

CACHE_CONTROL = "public, max-age=60"  # same query, same answer for a minute; no personal data
TOO_SHORT = OpenApiResponse(SearchErrorSerializer, description="query_too_short")
MIN_CHARS = 2


def _query(serializer_class: type[SearchQuerySerializer], request: Request) -> dict[str, Any]:
    query = serializer_class(data=request.query_params)
    query.is_valid(raise_exception=True)
    return dict(query.validated_data)


def _too_short(text: str) -> Response | None:
    if len(text.strip()) < MIN_CHARS:
        return Response({"code": "query_too_short"}, status=status.HTTP_400_BAD_REQUEST)
    return None


def _cached(response: Response) -> Response:
    response["Cache-Control"] = CACHE_CONTROL
    return response


class SearchView(PublicCmsView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "search"

    @extend_schema(
        operation_id="search_preview",
        tags=["search"],
        parameters=[SearchQuerySerializer],
        responses={200: SearchPreviewSerializer, 400: TOO_SHORT},
    )
    def get(self, request: Request) -> Response:
        params = _query(SearchQuerySerializer, request)
        if (error := _too_short(params["q"])) is not None:
            return error
        language = params["locale"]
        outcome = engine.search(params["q"])
        per_kind = int(settings.SEARCH["PREVIEW_PER_KIND"])
        with translation.override(language):
            groups = [
                {
                    "kind": kind,
                    "total": len(outcome.keys(kind)),
                    "results": rows(kind, outcome.keys(kind)[:per_kind], language),
                }
                for kind in engine.ALL_KINDS
            ]
        payload = {"query": outcome.query, "semantic": outcome.semantic, "groups": groups}
        return _cached(Response(SearchPreviewSerializer(payload).data))


class SearchKindView(PublicCmsView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "search"

    @extend_schema(
        operation_id="search_kind",
        tags=["search"],
        parameters=[
            SearchPageQuerySerializer,
            OpenApiParameter("kind", str, OpenApiParameter.PATH, enum=engine.ALL_KINDS),
        ],
        responses={200: SearchPageSerializer, 400: TOO_SHORT, 404: OpenApiResponse()},
    )
    def get(self, request: Request, kind: str) -> Response:
        if kind not in Kind.values:
            raise NotFound("not_found")
        params = _query(SearchPageQuerySerializer, request)
        if (error := _too_short(params["q"])) is not None:
            return error
        language, page = params["locale"], params["page"]
        size = int(settings.SEARCH["PAGE_SIZE"])
        outcome = engine.search(params["q"], kinds=[kind])
        keys = outcome.keys(kind)
        start = (page - 1) * size
        with translation.override(language):
            results = rows(kind, keys[start : start + size], language)
        payload = {
            "query": outcome.query,
            "semantic": outcome.semantic,
            "kind": kind,
            "count": len(keys),
            "next": page + 1 if start + size < len(keys) else None,
            "results": results,
        }
        return _cached(Response(SearchPageSerializer(payload).data))
