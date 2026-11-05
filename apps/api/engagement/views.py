"""Engagement API (contracts/engagement-api.md). Rules live in `likes`, `services`, `selectors`."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from django.http import Http404
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from accounts.views import AccountWriteThrottle

from . import likes, permissions, selectors, services, targets
from .models import Comment
from .names import short_name
from .serializers import (
    CommentCreateSerializer,
    CommentEditSerializer,
    CommentPageSerializer,
    CommentReportSerializer,
    CommentSerializer,
    CursorQuerySerializer,
    EngagementErrorSerializer,
    EngagementSummarySerializer,
    LikeStateSerializer,
    ReplyPageSerializer,
    ReportedSerializer,
)

NOT_PUBLIC = OpenApiResponse(description="No such public content")


class LikeThrottle(UserRateThrottle):
    scope = "like_write"


class CommentWriteThrottle(UserRateThrottle):
    scope = "comment_write"


class CommentReportThrottle(UserRateThrottle):
    scope = "comment_report"


def _target(kind: str, key: UUID) -> targets.Target:
    target = targets.resolve(kind, key)
    if target is None:
        raise Http404
    return target


def _comment(comment_id: int) -> tuple[Comment, targets.Target]:
    """A comment on content that is public now."""
    comment = Comment.objects.select_related("author").filter(pk=comment_id).first()
    target = targets.of_comment(comment) if comment is not None else None
    if comment is None or target is None:
        raise Http404
    return comment, target


def _no_store(response: Response, request: Request) -> Response:
    if request.user.is_authenticated:
        response["Cache-Control"] = "no-store"
    return response


def _one(comment: Comment, target: targets.Target, request: Request) -> dict[str, Any]:
    ctx = selectors.context_for(request.user, target)
    return selectors.payload(comment, ctx, [], comment.replies.count())


class EngagementSummaryView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        operation_id="engagement_summary",
        tags=["engagement"],
        responses={200: EngagementSummarySerializer, 404: NOT_PUBLIC},
    )
    def get(self, request: Request, kind: str, key: UUID) -> Response:
        target = _target(kind, key)
        ctx = selectors.context_for(request.user, target)
        your_name = None
        if ctx.viewer_id is not None:
            your_name = ctx.instructors.get(ctx.viewer_id) or short_name(ctx.viewer.full_name)
        return _no_store(
            Response(
                {
                    **likes.state(request.user, target),
                    "comment_count": selectors.visible_count(target),
                    "comments_open": target.comments_open,
                    "can_moderate": ctx.can_moderate,
                    "your_name": your_name,
                }
            ),
            request,
        )


class LikeView(APIView):
    """Idempotent: a retried or repeated press can't change the outcome (FR-001)."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [LikeThrottle]

    @extend_schema(
        operation_id="me_like_add",
        tags=["engagement"],
        request=None,
        responses={200: LikeStateSerializer, 404: NOT_PUBLIC},
    )
    def put(self, request: Request, kind: str, key: UUID) -> Response:
        return Response(likes.like(request.user, _target(kind, key)))

    @extend_schema(
        operation_id="me_like_remove",
        tags=["engagement"],
        request=None,
        responses={200: LikeStateSerializer, 404: NOT_PUBLIC},
    )
    def delete(self, request: Request, kind: str, key: UUID) -> Response:
        return Response(likes.unlike(request.user, _target(kind, key)))


class CommentListView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_throttles(self) -> list[Any]:
        return [CommentWriteThrottle()] if self.request.method == "POST" else []

    @extend_schema(
        operation_id="comments_list",
        tags=["engagement"],
        parameters=[CursorQuerySerializer],
        responses={200: CommentPageSerializer, 404: NOT_PUBLIC},
    )
    def get(self, request: Request, kind: str, key: UUID) -> Response:
        target = _target(kind, key)
        ctx = selectors.context_for(request.user, target)
        return _no_store(
            Response(selectors.discussion(target, ctx, request.query_params.get("cursor"))),
            request,
        )

    @extend_schema(
        operation_id="comments_create",
        tags=["engagement"],
        request=CommentCreateSerializer,
        responses={
            200: OpenApiResponse(CommentSerializer, description="A repeat within 60 s"),
            201: CommentSerializer,
            400: EngagementErrorSerializer,
            403: EngagementErrorSerializer,
            404: NOT_PUBLIC,
            409: EngagementErrorSerializer,
        },
    )
    def post(self, request: Request, kind: str, key: UUID) -> Response:
        target = _target(kind, key)
        body = CommentCreateSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        comment, created = services.create(
            request.user, target, body.validated_data["text"], body.validated_data.get("parent")
        )
        return Response(
            _one(comment, target, request),
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class CommentView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_throttles(self) -> list[Any]:
        return [AccountWriteThrottle()] if self.request.method != "GET" else []

    @extend_schema(
        operation_id="comment_thread",
        tags=["engagement"],
        description="The whole thread around a comment, for a link to it.",
        responses={200: CommentSerializer, 404: NOT_PUBLIC},
    )
    def get(self, request: Request, comment_id: int) -> Response:
        comment, target = _comment(comment_id)
        data = selectors.thread(comment, target, selectors.context_for(request.user, target))
        if data is None:
            raise Http404
        return _no_store(Response(data), request)

    @extend_schema(
        operation_id="comment_edit",
        tags=["engagement"],
        request=CommentEditSerializer,
        responses={
            200: CommentSerializer,
            400: EngagementErrorSerializer,
            403: EngagementErrorSerializer,
            404: NOT_PUBLIC,
        },
    )
    def patch(self, request: Request, comment_id: int) -> Response:
        _, target = _comment(comment_id)
        body = CommentEditSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        comment = services.edit(request.user, comment_id, body.validated_data["text"])
        return Response(_one(comment, target, request))

    @extend_schema(
        operation_id="comment_delete",
        tags=["engagement"],
        request=None,
        responses={204: None, 403: EngagementErrorSerializer, 404: NOT_PUBLIC},
    )
    def delete(self, request: Request, comment_id: int) -> Response:
        _comment(comment_id)
        services.delete(request.user, comment_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CommentRepliesView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        operation_id="comment_replies",
        tags=["engagement"],
        parameters=[CursorQuerySerializer],
        responses={200: ReplyPageSerializer, 404: NOT_PUBLIC},
    )
    def get(self, request: Request, comment_id: int) -> Response:
        comment, target = _comment(comment_id)
        ctx = selectors.context_for(request.user, target)
        return _no_store(
            Response(selectors.replies_page(comment, ctx, request.query_params.get("cursor"))),
            request,
        )


class CommentReportView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [CommentReportThrottle]

    @extend_schema(
        operation_id="comment_report",
        tags=["engagement"],
        request=CommentReportSerializer,
        responses={
            200: OpenApiResponse(ReportedSerializer, description="Already reported"),
            201: ReportedSerializer,
            403: EngagementErrorSerializer,
            404: NOT_PUBLIC,
        },
    )
    def post(self, request: Request, comment_id: int) -> Response:
        comment, _ = _comment(comment_id)
        if comment.state != Comment.State.VISIBLE or not (
            comment.author and comment.author.is_active
        ):
            raise Http404
        body = CommentReportSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        created = services.report(
            request.user,
            comment,
            body.validated_data["reason"],
            body.validated_data.get("note", ""),
        )
        return Response(
            {"reported": True}, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )


class _StaffActionView(APIView):
    """Instructors of the course and moderators, under the staff 2FA policy."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [AccountWriteThrottle]

    def _authorised(self, request: Request, comment_id: int) -> targets.Target:
        _, target = _comment(comment_id)
        permissions.require_staff_action(request, target)
        return target

    def _set(self, request: Request, comment_id: int, action: Any, value: bool) -> Response:
        target = self._authorised(request, comment_id)
        return Response(_one(action(comment_id, value), target, request))


STAFF_RESPONSES: dict[int, Any] = {
    200: CommentSerializer,
    403: EngagementErrorSerializer,
    404: NOT_PUBLIC,
    409: EngagementErrorSerializer,
}


class CommentPinView(_StaffActionView):
    @extend_schema(
        operation_id="comment_pin",
        tags=["engagement"],
        request=None,
        responses=STAFF_RESPONSES,
    )
    def put(self, request: Request, comment_id: int) -> Response:
        return self._set(request, comment_id, services.set_pinned, True)

    @extend_schema(
        operation_id="comment_unpin",
        tags=["engagement"],
        request=None,
        responses=STAFF_RESPONSES,
    )
    def delete(self, request: Request, comment_id: int) -> Response:
        return self._set(request, comment_id, services.set_pinned, False)


class CommentAnswerView(_StaffActionView):
    @extend_schema(
        operation_id="comment_mark_answer",
        tags=["engagement"],
        request=None,
        responses=STAFF_RESPONSES,
    )
    def put(self, request: Request, comment_id: int) -> Response:
        return self._set(request, comment_id, services.set_answer, True)

    @extend_schema(
        operation_id="comment_unmark_answer",
        tags=["engagement"],
        request=None,
        responses=STAFF_RESPONSES,
    )
    def delete(self, request: Request, comment_id: int) -> Response:
        return self._set(request, comment_id, services.set_answer, False)


class CommentHideView(_StaffActionView):
    @extend_schema(
        operation_id="comment_hide",
        tags=["engagement"],
        request=None,
        responses={
            204: None,
            403: EngagementErrorSerializer,
            404: NOT_PUBLIC,
            409: EngagementErrorSerializer,
        },
    )
    def post(self, request: Request, comment_id: int) -> Response:
        self._authorised(request, comment_id)
        services.hide_or_raise(comment_id, request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)
