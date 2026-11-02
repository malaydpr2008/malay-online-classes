"""Headless CMS endpoints (contracts/cms-api.md). Public, read-only."""

from __future__ import annotations

from typing import Any

from django.apps import apps
from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.core.signing import BadSignature, SignatureExpired, TimestampSigner
from django.utils import translation
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from wagtail_headless_preview.models import PagePreview

from . import api
from .models import BasePage
from .paths import canonical_path, find_live_page, localized
from .serializers import (
    CmsPageSerializer,
    LocaleQuerySerializer,
    PagePathSerializer,
    PreviewQuerySerializer,
    ResolveQuerySerializer,
    SiteChromeSerializer,
)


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
        responses={200: CmsPageSerializer, 404: OpenApiResponse(description="preview_expired")},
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
        if not isinstance(page, BasePage):
            raise NotFound("preview_expired")
        language = page.locale.language_code
        path = (canonical_path(page) if page.pk else None) or f"/{page.slug}"
        with translation.override(language):
            payload = api.page_payload(page, language=language, fallback=False, path=path)
        response = Response(CmsPageSerializer(payload).data)
        response["Cache-Control"] = "no-store"
        return response
