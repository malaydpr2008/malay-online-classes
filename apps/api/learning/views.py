"""A learner's own progress (contracts/progress-api.md): signed-in users only, own records only."""

from __future__ import annotations

from typing import Any, cast
from uuid import UUID

from django.http import Http404
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from accounts.models import User
from accounts.views import AccountWriteThrottle
from cms.serializers import LocaleQuerySerializer
from courses.public import public_courses, public_lesson_facts
from courses.views import language_of

from . import bookmarks, lists, progress, services
from .serializers import (
    CourseProgressDetailSerializer,
    CourseProgressSummarySerializer,
    LearningCourseSerializer,
    LearningCoursesPageSerializer,
    LearningCoursesQuerySerializer,
    LearningPathProgressSerializer,
    LearningPathsPageSerializer,
    LessonStateSerializer,
    MergeEntrySerializer,
    MergeRequestSerializer,
    MergeResultSerializer,
    PageQuerySerializer,
    ReportSerializer,
    RingQuerySerializer,
    SavedItemsPageSerializer,
    SavedStateSerializer,
)

NOT_PUBLIC = OpenApiResponse(description="No such public lesson or course")
MERGE_LIMIT = 500
RING_LIMIT = 48


class ProgressWriteThrottle(UserRateThrottle):
    scope = "progress_write"


class ProgressMergeThrottle(UserRateThrottle):
    scope = "progress_merge"


def _user(request: Request) -> User:
    return cast(User, request.user)


def _facts(lesson_key: UUID) -> dict[str, Any]:
    facts = public_lesson_facts(lesson_key)
    if facts is None:
        raise Http404
    return facts


def _course(course_key: UUID) -> Any:
    course = public_courses().filter(translation_key=course_key).first()
    if course is None:
        raise Http404
    return course


class LessonProgressView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ProgressWriteThrottle]

    @extend_schema(
        operation_id="me_progress_lesson_report",
        tags=["progress"],
        request=ReportSerializer,
        responses={200: LessonStateSerializer, 404: NOT_PUBLIC},
    )
    def put(self, request: Request, lesson_key: UUID) -> Response:
        body = ReportSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        row = services.report(
            _user(request),
            _facts(lesson_key),
            body.validated_data["position"],
            body.validated_data["percent"],
        )
        return Response(progress.lesson_state(row, lesson_key))


class ProgressMergeView(APIView):
    """A Visitor's device progress, after sign-in (FR-016, FR-017). One bad entry can't fail others,
    so entries are validated one by one; only an unusable body is a 400."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ProgressMergeThrottle]

    @extend_schema(
        operation_id="me_progress_merge",
        tags=["progress"],
        request=MergeRequestSerializer,
        responses={200: MergeResultSerializer},
    )
    def post(self, request: Request) -> Response:
        entries = request.data.get("entries") if isinstance(request.data, dict) else None
        if not isinstance(entries, list):
            raise ValidationError({"entries": "A list is required."})
        valid = []
        for raw in entries[:MERGE_LIMIT]:
            entry = MergeEntrySerializer(data=raw)
            if entry.is_valid():
                valid.append(entry.validated_data)
        merged = services.merge(_user(request), valid)
        return Response({"merged": merged, "skipped": len(entries) - merged})


class LessonCompleteView(APIView):
    """Mark complete and its undo (FR-008): idempotent."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [AccountWriteThrottle]

    @extend_schema(
        operation_id="me_progress_lesson_complete",
        tags=["progress"],
        request=None,
        responses={200: LessonStateSerializer, 404: NOT_PUBLIC},
    )
    def post(self, request: Request, lesson_key: UUID) -> Response:
        row = services.mark_complete(_user(request), _facts(lesson_key))
        return Response(progress.lesson_state(row, lesson_key))

    @extend_schema(
        operation_id="me_progress_lesson_complete_undo",
        tags=["progress"],
        request=None,
        responses={200: LessonStateSerializer, 404: NOT_PUBLIC},
    )
    def delete(self, request: Request, lesson_key: UUID) -> Response:
        row = services.undo_complete(_user(request), _facts(lesson_key))
        return Response(progress.lesson_state(row, lesson_key))


class CourseProgressView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="me_progress_course_retrieve",
        tags=["progress"],
        parameters=[LocaleQuerySerializer],
        responses={200: CourseProgressDetailSerializer, 404: NOT_PUBLIC},
    )
    def get(self, request: Request, course_key: UUID) -> Response:
        item = progress.course_progress(_user(request), [_course(course_key)])[0]
        user = _user(request)
        keys = {lesson.pk: lesson.translation_key for lesson in item.lessons}
        return Response(
            {
                **progress.summary_payloads([item], language_of(request))[0],
                "lessons": [progress.lesson_state(row, keys[pk]) for pk, row in item.rows.items()],
                **bookmarks.saved_in_course(user, item.course, keys),
            }
        )


class CourseProgressListView(APIView):
    """Summaries for the course cards on a page (research R10)."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="me_progress_courses_list",
        tags=["progress"],
        parameters=[RingQuerySerializer, LocaleQuerySerializer],
        responses={200: CourseProgressSummarySerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        query = RingQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        raw = [key for key in query.validated_data["keys"].split(",") if key]
        if len(raw) > RING_LIMIT:
            raise ValidationError({"keys": f"At most {RING_LIMIT} keys."})
        keys = []
        for key in raw:
            try:
                keys.append(UUID(key))
            except ValueError:
                continue  # an unknown key has no progress
        return Response(lists.progress_for_keys(_user(request), keys, language_of(request)))


class ContinueLearningView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="me_learning_continue",
        tags=["progress"],
        parameters=[LocaleQuerySerializer],
        responses={200: LearningCourseSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        return Response(lists.continue_learning(_user(request), language_of(request)))


class LearningCoursesView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="me_learning_courses",
        tags=["progress"],
        parameters=[LearningCoursesQuerySerializer],
        responses={200: LearningCoursesPageSerializer},
    )
    def get(self, request: Request) -> Response:
        query = LearningCoursesQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        data = query.validated_data
        return Response(
            lists.learning_courses(_user(request), data["status"], data["page"], data["locale"])
        )


class LearningPathsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="me_learning_paths",
        tags=["progress"],
        parameters=[PageQuerySerializer],
        responses={200: LearningPathsPageSerializer},
    )
    def get(self, request: Request) -> Response:
        query = PageQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        data = query.validated_data
        return Response(lists.learning_paths(_user(request), data["page"], data["locale"]))


class LearningPathView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="me_learning_path",
        tags=["progress"],
        parameters=[LocaleQuerySerializer],
        responses={200: LearningPathProgressSerializer, 404: NOT_PUBLIC},
    )
    def get(self, request: Request, path_key: UUID) -> Response:
        payload = lists.learning_path(_user(request), path_key, language_of(request))
        if payload is None:
            raise Http404
        return Response(payload)


class BookmarkListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="me_bookmarks_list",
        tags=["progress"],
        parameters=[PageQuerySerializer],
        responses={200: SavedItemsPageSerializer},
    )
    def get(self, request: Request) -> Response:
        query = PageQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        data = query.validated_data
        return Response(bookmarks.saved_items(_user(request), data["page"], data["locale"]))


class BookmarkView(APIView):
    """Save and unsave: idempotent (FR-025)."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [AccountWriteThrottle]

    @extend_schema(
        operation_id="me_bookmark_save",
        tags=["progress"],
        request=None,
        responses={200: SavedStateSerializer, 404: NOT_PUBLIC},
    )
    def put(self, request: Request, kind: str, key: UUID) -> Response:
        if kind not in bookmarks.KINDS or not bookmarks.save(_user(request), kind, key):
            raise Http404
        return Response({"saved": True})

    @extend_schema(
        operation_id="me_bookmark_remove",
        tags=["progress"],
        request=None,
        responses={200: SavedStateSerializer},
    )
    def delete(self, request: Request, kind: str, key: UUID) -> Response:
        if kind not in bookmarks.KINDS:
            raise Http404
        bookmarks.unsave(_user(request), kind, key)
        return Response({"saved": False})
