"""Headless CMS endpoints (contracts/cms-api.md). Public, read-only."""

from __future__ import annotations

import logging
from typing import Any

from django.apps import apps
from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.core.cache import cache
from django.core.signing import BadSignature, SignatureExpired, TimestampSigner
from django.utils import translation
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from wagtail_headless_preview.models import PagePreview

from . import api, preview_builders, preview_serializers
from .blocks import SavedContentBlock
from .models import SAVED_PREVIEW_CACHE_PREFIX, BasePage
from .paths import canonical_path, find_live_page, localized
from .preview import previewing
from .preview_serializers import PreviewPayloadSerializer
from .serializers import (
    CmsPageSerializer,
    LocaleQuerySerializer,
    PagePathSerializer,
    PreviewQuerySerializer,
    ResolveQuerySerializer,
    SavedBlockPreviewQuerySerializer,
    SavedBlockPreviewSerializer,
    SiteChromeSerializer,
)

logger = logging.getLogger(__name__)


class PublicCmsView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list[Any] = []  # anonymous reads: no session or CSRF work


class ResolvePageView(PublicCmsView):
    @extend_schema(
        operation_id="cms_page_resolve",
        parameters=[ResolveQuerySerializer],
        responses={
            200: CmsPageSerializer,
            404: OpenApiResponse(description="No live page at this path"),
        },
    )
    def get(self, request: Request) -> Response:
        query = ResolveQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        language: str = query.validated_data["locale"]
        source = find_live_page(query.validated_data["path"])
        if source is None or not isinstance(source, BasePage):
            raise NotFound("No page at this path.")
        page, fallback = localized(source, language)
        with translation.override(language):
            payload = api.page_payload(
                page, language=language, fallback=fallback, path=canonical_path(source) or "/"
            )
        return Response(CmsPageSerializer(payload).data)


class PagePathsView(PublicCmsView):
    @extend_schema(operation_id="cms_page_paths", responses={200: PagePathSerializer(many=True)})
    def get(self, request: Request) -> Response:
        return Response(PagePathSerializer(api.paths_payload(), many=True).data)


class SiteChromeView(PublicCmsView):
    @extend_schema(
        operation_id="cms_site",
        parameters=[LocaleQuerySerializer],
        responses={200: SiteChromeSerializer},
    )
    def get(self, request: Request) -> Response:
        query = LocaleQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        language: str = query.validated_data["locale"]
        with translation.override(language):
            payload = api.site_payload(language)
        return Response(SiteChromeSerializer(payload).data)


class PreviewView(PublicCmsView):
    """A draft from the admin's preview (research R6); the signed, short-lived token is the key."""

    @extend_schema(
        operation_id="cms_preview",
        parameters=[PreviewQuerySerializer],
        responses={
            200: PreviewPayloadSerializer,
            404: OpenApiResponse(description="preview_expired"),
            409: OpenApiResponse(
                description="preview_unavailable: the draft could not be drawn (logged)"
            ),
        },
    )
    def get(self, request: Request) -> Response:
        query = PreviewQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        token: str = query.validated_data["token"]
        try:
            app_label, model_name = query.validated_data["content_type"].split(".", 1)
            model = apps.get_model(app_label, model_name)
            TimestampSigner(salt="headlesspreview.token").unsign(
                token, max_age=settings.CMS_PREVIEW_MAX_AGE
            )
            preview = PagePreview.objects.get(
                content_type=ContentType.objects.get_for_model(model), token=token
            )
        except (
            ValueError,
            LookupError,
            BadSignature,
            SignatureExpired,
            PagePreview.DoesNotExist,
        ) as exc:
            raise NotFound("preview_expired") from exc
        page = preview.as_page()
        language = page.locale.language_code
        # slice 018d US3: every page type is drawn with its own layout (cms.preview_builders);
        # anything that fails is logged and answered "unavailable", never "expired"
        try:
            with translation.override(language), previewing():
                data = preview_serializers.serialize(preview_builders.build(page, language))
        except Exception:
            logger.exception("preview failed: page %s (%s)", page.pk, type(page).__name__)
            response = Response({"detail": "preview_unavailable"}, status=409)
        else:
            response = Response(data)
        response["Cache-Control"] = "no-store"
        return response


class SavedBlockPreviewView(PublicCmsView):
    """A saved block from the admin's preview (slice 018a, contracts/api.md): token is the key."""

    @extend_schema(
        operation_id="cms_saved_block_preview",
        parameters=[SavedBlockPreviewQuerySerializer],
        responses={
            200: SavedBlockPreviewSerializer,
            404: OpenApiResponse(description="preview_expired"),
        },
    )
    def get(self, request: Request) -> Response:
        query = SavedBlockPreviewQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        data = cache.get(f"{SAVED_PREVIEW_CACHE_PREFIX}{query.validated_data['token']}")
        if not data:
            raise NotFound("preview_expired")
        stream = SavedContentBlock()
        with translation.override(data["language"]), previewing():
            body = stream.get_api_representation(stream.to_python(data["content"]))
        payload = {"language": data["language"], "name": data["name"], "body": body}
        response = Response(SavedBlockPreviewSerializer(payload).data)
        response["Cache-Control"] = "no-store"
        response["X-Robots-Tag"] = "noindex"
        return response
