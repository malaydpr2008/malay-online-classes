"""Public, read-only courses API (contracts/courses-api.md)."""

from __future__ import annotations

from django.utils import translation
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.response import Response

from cms.views import PublicCmsView

from . import api, redirects
from .public import public_course, public_paths, public_subjects
from .serializers import (
    CatalogRowsSerializer,
    CatalogSerializer,
    CourseDetailSerializer,
    CoursePathsSerializer,
    LearningPathDetailSerializer,
    LessonDetailSerializer,
    LocaleQuerySerializer,
    MasterclassSerializer,
    PathCardSerializer,
    RedirectQuerySerializer,
    RedirectSerializer,
    SubjectDetailSerializer,
    SubjectSerializer,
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


class MasterclassView(PublicCmsView):
    @extend_schema(
        operation_id="courses_masterclass",
        parameters=[LocaleQuerySerializer],
        responses={200: MasterclassSerializer, 404: OpenApiResponse(description="not_found")},
    )
    def get(self, request: Request, slug: str) -> Response:
        language = language_of(request)
        course = public_course(slug)
        if course is None:
            raise NotFound("not_found")
        with translation.override(language):
            payload = api.masterclass_payload(course, language)
        if payload is None:
            raise NotFound("not_found")
        return cached(Response(MasterclassSerializer(payload).data))


class CoursePathsView(PublicCmsView):
    @extend_schema(operation_id="courses_paths", responses={200: CoursePathsSerializer(many=True)})
    def get(self, request: Request) -> Response:
        return cached(Response(CoursePathsSerializer(api.course_paths_payload(), many=True).data))


def _many(name: str, description: str) -> OpenApiParameter:
    return OpenApiParameter(
        name, OpenApiTypes.STR, many=True, explode=True, description=description
    )


class CatalogView(PublicCmsView):
    """`/courses` with facets, sort and paging (FR-018, FR-019); unknown values are ignored."""

    @extend_schema(
        operation_id="courses_catalog",
        parameters=[
            LocaleQuerySerializer,
            _many("subject", "Subject slugs (OR)"),
            _many("format", "series | masterclass | text (OR)"),
            _many("level", "beginner | intermediate | advanced | all (OR)"),
            _many("language", "en | hi | bilingual (OR)"),
            _many("duration", "lt1h | 1to5h | gt5h (OR)"),
            _many("tag", "Tag slugs (OR); for carousels, not a visible facet"),
            OpenApiParameter("q", OpenApiTypes.STR, description="Search words (slice 010)"),
            OpenApiParameter("featured", OpenApiTypes.BOOL),
            OpenApiParameter(
                "sort",
                OpenApiTypes.STR,
                enum=["relevance", "recommended", "newest", "shortest", "most_watched"],
                description="Default: relevance with `q`, else recommended",
            ),
            OpenApiParameter("page", OpenApiTypes.INT, description="1-based; 24 per page"),
            OpenApiParameter(
                "through_page", OpenApiTypes.BOOL, description="Return pages 1 to `page` (max 10)"
            ),
        ],
        responses={200: CatalogSerializer},
    )
    def get(self, request: Request) -> Response:
        language = language_of(request)
        with translation.override(language):
            payload = api.catalog_payload(request.query_params, language)
        return cached(Response(CatalogSerializer(payload).data))


class CatalogRowsView(PublicCmsView):
    @extend_schema(
        operation_id="courses_rows",
        parameters=[LocaleQuerySerializer],
        responses={200: CatalogRowsSerializer},
    )
    def get(self, request: Request) -> Response:
        language = language_of(request)
        with translation.override(language):
            payload = api.rows_payload(language)
        return cached(Response(CatalogRowsSerializer(payload).data))


class SubjectListView(PublicCmsView):
    @extend_schema(
        operation_id="subjects_list",
        parameters=[LocaleQuerySerializer],
        responses={200: SubjectSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        language = language_of(request)
        subjects = [api.subject_payload(s, language, full=False) for s in public_subjects()]
        return cached(Response(SubjectSerializer(subjects, many=True).data))


class SubjectDetailView(PublicCmsView):
    @extend_schema(
        operation_id="subjects_detail",
        parameters=[LocaleQuerySerializer],
        responses={200: SubjectDetailSerializer, 404: OpenApiResponse(description="not_found")},
    )
    def get(self, request: Request, slug: str) -> Response:
        language = language_of(request)
        subject = public_subjects().filter(slug=slug).select_related("locale").first()
        if subject is None:
            raise NotFound("not_found")
        with translation.override(language):
            payload = api.subject_payload(subject, language, full=True)
        return cached(Response(SubjectDetailSerializer(payload).data))


class LearningPathListView(PublicCmsView):
    @extend_schema(
        operation_id="learning_paths_list",
        parameters=[LocaleQuerySerializer],
        responses={200: PathCardSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        language = language_of(request)
        cards = api.path_cards(public_paths(), language)
        return cached(Response(PathCardSerializer(cards, many=True).data))


class LearningPathDetailView(PublicCmsView):
    @extend_schema(
        operation_id="learning_paths_detail",
        parameters=[LocaleQuerySerializer],
        responses={
            200: LearningPathDetailSerializer,
            404: OpenApiResponse(description="not_found"),
        },
    )
    def get(self, request: Request, slug: str) -> Response:
        language = language_of(request)
        path = public_paths().filter(slug=slug).first()
        if path is None:
            raise NotFound("not_found")
        with translation.override(language):
            payload = api.learning_path_payload(path, language)
        return cached(Response(LearningPathDetailSerializer(payload).data))


class RedirectResolveView(PublicCmsView):
    """Old path → current path, asked by the web only after a 404 (research R11)."""

    @extend_schema(
        operation_id="redirects_resolve",
        parameters=[RedirectQuerySerializer],
        responses={200: RedirectSerializer, 404: OpenApiResponse(description="not_found")},
    )
    def get(self, request: Request) -> Response:
        query = RedirectQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        target = redirects.resolve(query.validated_data["path"])
        if target is None:
            raise NotFound("not_found")
        return cached(Response(RedirectSerializer({"to": target, "permanent": True}).data))
