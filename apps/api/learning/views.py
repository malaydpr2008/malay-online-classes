"""A learner's own progress (contracts/progress-api.md): signed-in users only, own records only."""

from __future__ import annotations

from typing import Any, cast
from uuid import UUID

from django.http import Http404
from drf_spectacular.utils import OpenApiResponse, extend_schema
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

from . import progress, services
from .serializers import CourseProgressDetailSerializer, LessonStateSerializer, ReportSerializer

NOT_PUBLIC = OpenApiResponse(description="No such public lesson or course")


class ProgressWriteThrottle(UserRateThrottle):
    scope = "progress_write"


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
        keys = {lesson.pk: lesson.translation_key for lesson in item.lessons}
        return Response(
            {
                **progress.summary_payloads([item], language_of(request))[0],
                "lessons": [progress.lesson_state(row, keys[pk]) for pk, row in item.rows.items()],
            }
        )
