"""Engagement API (contracts/engagement-api.md). Rules live in `likes`, `services`, `selectors`."""

from __future__ import annotations

from uuid import UUID

from django.http import Http404
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from . import likes, targets
from .models import Comment
from .serializers import EngagementSummarySerializer, LikeStateSerializer

NOT_PUBLIC = OpenApiResponse(description="No such public content")


class LikeThrottle(UserRateThrottle):
    scope = "like_write"


def _target(kind: str, key: UUID) -> targets.Target:
    target = targets.resolve(kind, key)
    if target is None:
        raise Http404
    return target


def _no_store(response: Response, request: Request) -> Response:
    if request.user.is_authenticated:
        response["Cache-Control"] = "no-store"
    return response


class EngagementSummaryView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        operation_id="engagement_summary",
        tags=["engagement"],
        responses={200: EngagementSummarySerializer, 404: NOT_PUBLIC},
    )
    def get(self, request: Request, kind: str, key: UUID) -> Response:
        target = _target(kind, key)
        count = Comment.objects.filter(
            state=Comment.State.VISIBLE, author__is_active=True, **target.filter
        ).count()
        return _no_store(
            Response(
                {
                    **likes.state(request.user, target),
                    "comment_count": count,
                    "comments_open": target.comments_open,
                    "can_moderate": False,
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
