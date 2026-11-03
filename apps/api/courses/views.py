"""Public, read-only courses API (contracts/courses-api.md)."""

from __future__ import annotations

from django.utils import translation
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.response import Response

from cms.views import PublicCmsView

from . import api
from .public import public_course
from .serializers import (
    CourseDetailSerializer,
    CoursePathsSerializer,
    LessonDetailSerializer,
    LocaleQuerySerializer,
)

CACHE_CONTROL = "public, max-age=60"


def language_of(request: Request) -> str:
    query = LocaleQuerySerializer(data=request.query_params)
    query.is_valid(raise_exception=True)
    return str(query.validated_data["locale"])


def cached(response: Response) -> Response:
    response["Cache-Control"] = CACHE_CONTROL
    return response


class CourseDetailView(PublicCmsView):
    @extend_schema(
        operation_id="courses_detail",
        parameters=[LocaleQuerySerializer],
        responses={200: CourseDetailSerializer, 404: OpenApiResponse(description="not_found")},
    )
    def get(self, request: Request, slug: str) -> Response:
        language = language_of(request)
        course = public_course(slug)
        if course is None:
            raise NotFound("not_found")
        with translation.override(language):
            payload = api.course_payload(course, language)
        return cached(Response(CourseDetailSerializer(payload).data))


class LessonDetailView(PublicCmsView):
    @extend_schema(
        operation_id="courses_lesson",
        parameters=[LocaleQuerySerializer],
        responses={200: LessonDetailSerializer, 404: OpenApiResponse(description="not_found")},
    )
    def get(self, request: Request, slug: str, lesson: str) -> Response:
        language = language_of(request)
        course = public_course(slug)
        if course is None:
            raise NotFound("not_found")
        with translation.override(language):
            payload = api.lesson_payload(course, lesson, language)
        if payload is None:
            raise NotFound("not_found")
        return cached(Response(LessonDetailSerializer(payload).data))


class CoursePathsView(PublicCmsView):
    @extend_schema(operation_id="courses_paths", responses={200: CoursePathsSerializer(many=True)})
    def get(self, request: Request) -> Response:
        return cached(Response(CoursePathsSerializer(api.course_paths_payload(), many=True).data))
