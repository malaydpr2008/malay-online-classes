"""The public page: its people's side, and the picture everybody sees (slice 025 US5).

What anybody reads of the page itself is part of `open/{slug}/` (`api_members.py`).
"""

from __future__ import annotations

from typing import Any

from django.http import Http404, HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from . import pages, papers, registrations
from .api import InstituteView, SetuView, _user
from .api_students import CONFLICT, HEAD, checked, pick, sent_file
from .models import PagePicture, PublicPage, Role
from .shapes import (
    PageContentSerializer,
    PageFileFormSerializer,
    PageFileSerializer,
    PageSerializer,
)

PAGE_PEOPLE = {*HEAD, Role.PAGE_MANAGER.value}
JPEG = {(200, "image/jpeg"): OpenApiTypes.BINARY}


class PageBase(InstituteView):
    def answer(self, page: PublicPage) -> Response:
        page.institute = self.institute
        written = pages.content(page)
        body = {
            "state": page.state,
            "reason": page.reason,
            "public": page.live is not None,
            "content": written,
            "shown": pages.shown(self.institute, written),
        }
        return Response(PageSerializer(body).data)


class PageView(PageBase):
    needs = {"GET": PAGE_PEOPLE, "PUT": PAGE_PEOPLE}

    @extend_schema(operation_id="setu_page_retrieve", tags=["setu"], responses=PageSerializer)
    def get(self, request: Request, slug: str) -> Response:
        return self.answer(pages.page_of(self.institute))

    @extend_schema(
        operation_id="setu_page_update",
        tags=["setu"],
        request=PageContentSerializer,
        responses={200: PageSerializer, 409: CONFLICT},
    )
    def put(self, request: Request, slug: str) -> Response:
        """Saved for its people only. A page that waited has to be sent again."""
        values = checked(PageContentSerializer, request.data)
        # plain lists and dictionaries: this is kept as JSON
        values["teachers"] = [dict(row) for row in values["teachers"]]
        values["pictures"] = [dict(row) for row in values["pictures"]]
        return self.answer(pages.save(self.institute, values))


class PageSendView(PageBase):
    needs = {"POST": PAGE_PEOPLE}

    @extend_schema(
        operation_id="setu_page_send",
        tags=["setu"],
        request=None,
        responses={200: PageSerializer, 409: CONFLICT},
    )
    def post(self, request: Request, slug: str) -> Response:
        return self.answer(pages.send(self.institute, _user(request)))


class PageFilesView(InstituteView):
    needs = {"POST": PAGE_PEOPLE}
    parser_classes = [MultiPartParser]

    @extend_schema(
        operation_id="setu_page_pictures_create",
        tags=["setu"],
        request={"multipart/form-data": PageFileFormSerializer},
        responses={201: PageFileSerializer, 409: CONFLICT},
    )
    def post(self, request: Request, slug: str) -> Response:
        """Kept for a day, or as long as the saved page names it."""
        values = checked(PageFileFormSerializer, request.data)
        try:
            picture = pages.add_picture(self.institute, values["kind"], values["file"])
        except papers.BadPaper as error:
            raise serializers.ValidationError({"file": [str(error)]}) from None
        return Response(PageFileSerializer(picture.size()).data, status=status.HTTP_201_CREATED)


class PageFileView(InstituteView):
    needs = {"GET": PAGE_PEOPLE}

    @extend_schema(operation_id="setu_page_pictures_retrieve", tags=["setu"], responses=JPEG)
    def get(self, request: Request, slug: str, pk: int) -> HttpResponse:
        picture = pick(PagePicture.objects.of(self.institute), pk)
        return sent_file(bytes(picture.content), "image/jpeg", f"picture-{pk}.jpg")


class OpenPictureView(SetuView):
    """Of the published page only. A picture never changes under its number."""

    permission_classes = [AllowAny]

    @extend_schema(operation_id="setu_open_picture", tags=["setu"], responses=JPEG)
    def get(self, request: Request, slug: str, pk: int) -> HttpResponse:
        institute = registrations.open_institute(slug)
        picture = pages.public_picture(institute, pk) if institute else None
        if picture is None:
            raise Http404
        return sent_file(bytes(picture.content), "image/jpeg", f"picture-{pk}.jpg")

    def finalize_response(self, *args: Any, **kwargs: Any) -> Any:
        response = super().finalize_response(*args, **kwargs)
        if response.status_code == 200:
            response["Cache-Control"] = "public, max-age=3600"
        return response
