"""Q&A API (contracts/qa-api.md). Rules live in `services`; reads in `selectors`."""

from __future__ import annotations

import base64
from typing import Any, cast

from django.utils import translation
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle, UserRateThrottle
from rest_framework.views import APIView

from accounts.models import User
from cms.serializers import LocaleQuerySerializer
from cms.views import PublicCmsView
from courses.api import subject_ref
from courses.public import localized_page, localized_snippet
from courses.views import cached, language_of
from engagement.names import short_name

from . import selectors, services
from .models import QuestionSuggestion
from .public import is_public, public_question, question_path
from .serializers import (
    QaErrorSerializer,
    QuestionDetailSerializer,
    QuestionListQuerySerializer,
    QuestionListSerializer,
    SimilarQuestionsSerializer,
    SimilarRequestSerializer,
    SuggestionCreateSerializer,
    SuggestionListQuerySerializer,
    SuggestionPageSerializer,
    SuggestionSerializer,
    SuggestionUpdateSerializer,
)

NOT_FOUND = OpenApiResponse(description="not_found")
SUGGESTION_PAGE = 20


class SuggestionWriteThrottle(UserRateThrottle):
    scope = "suggestion_write"


# ── Questions (public) ──────────────────────────────────────────────────────────────────────


class QuestionListView(PublicCmsView):
    @extend_schema(
        operation_id="questions_list",
        tags=["qa"],
        parameters=[QuestionListQuerySerializer],
        responses={200: QuestionListSerializer},
    )
    def get(self, request: Request) -> Response:
        language = language_of(request)
        with translation.override(language):
            payload = selectors.list_payload(request.query_params, language)
        return cached(Response(QuestionListSerializer(payload).data))


class SimilarQuestionsView(PublicCmsView):
    """Answered Questions like the one being typed on /answers/ask (slice 010 US4, FR-017, FR-018).
    A POST so the draft never appears in a URL or access log; it is not stored, logged or cached."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "search_similar"

    @extend_schema(
        operation_id="questions_similar",
        tags=["qa"],
        request=SimilarRequestSerializer,
        responses={200: SimilarQuestionsSerializer, 400: OpenApiResponse(description="too_short")},
    )
    def post(self, request: Request) -> Response:
        body = SimilarRequestSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        language = body.validated_data["locale"]
        with translation.override(language):
            payload = selectors.similar_payload(body.validated_data["text"], language)
        response = Response(SimilarQuestionsSerializer(payload).data)
        response["Cache-Control"] = "no-store"
        return response


class QuestionDetailView(PublicCmsView):
    @extend_schema(
        operation_id="questions_detail",
        tags=["qa"],
        parameters=[LocaleQuerySerializer],
        responses={200: QuestionDetailSerializer, 404: NOT_FOUND},
    )
    def get(self, request: Request, slug: str) -> Response:
        language = language_of(request)
        question = public_question(slug)
        if question is None:
            raise NotFound("not_found")
        with translation.override(language):
            payload = selectors.detail_payload(question, language)
        return cached(Response(QuestionDetailSerializer(payload).data))


# ── Suggestions (the learner's own) ─────────────────────────────────────────────────────────


def suggestion_payload(row: QuestionSuggestion, language: str) -> dict[str, Any]:
    question = row.question if row.question is not None and is_public(row.question) else None
    served_title = None
    if question is not None:
        served_title = localized_page(question, language)[0].title
    subject = localized_snippet(row.subject, language) if row.subject else None
    declined = row.status == QuestionSuggestion.Status.DECLINED
    return {
        "id": row.pk,
        "title": row.title,
        "details": row.details,
        "subject": subject_ref(subject) if subject else None,
        "status": row.status,
        "decline_reason": row.decline_reason if declined and row.decline_reason else None,
        "staff_note": row.staff_note if declined and row.staff_note else None,
        "question": {"slug": question.slug, "title": served_title, "path": question_path(question)}
        if question is not None
        else None,
        "credit_consent": row.credit_consent,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
    }  # fmt: skip


def _encode(row: QuestionSuggestion) -> str:
    return base64.urlsafe_b64encode(str(row.pk).encode()).decode()


def _decode(cursor: str | None) -> int | None:
    if not cursor:
        return None
    try:
        return int(base64.urlsafe_b64decode(cursor.encode()).decode())
    except (ValueError, UnicodeDecodeError):
        return None


def _user(request: Request) -> User:
    return cast(User, request.user)


def _no_store(response: Response) -> Response:
    response["Cache-Control"] = "no-store"
    return response


class SuggestionListView(APIView):
    permission_classes = [IsAuthenticated]

    def get_throttles(self) -> list[Any]:
        return [SuggestionWriteThrottle()] if self.request.method == "POST" else []

    @extend_schema(
        operation_id="me_question_suggestions_list",
        tags=["qa"],
        parameters=[SuggestionListQuerySerializer],
        responses={200: SuggestionPageSerializer},
    )
    def get(self, request: Request) -> Response:
        language = language_of(request)
        rows = QuestionSuggestion.objects.filter(user=_user(request)).select_related(
            "subject", "question"
        )
        before = _decode(request.query_params.get("cursor"))
        if before is not None:
            rows = rows.filter(pk__lt=before)
        page = list(rows.order_by("-pk")[: SUGGESTION_PAGE + 1])
        more = len(page) > SUGGESTION_PAGE
        page = page[:SUGGESTION_PAGE]
        with translation.override(language):
            payload = {
                "next": _encode(page[-1]) if more else None,
                "results": [suggestion_payload(row, language) for row in page],
                "subjects": selectors.subject_choices(language),
                "your_name": short_name(_user(request).full_name),
            }
        return _no_store(Response(SuggestionPageSerializer(payload).data))

    @extend_schema(
        operation_id="me_question_suggestions_create",
        parameters=[LocaleQuerySerializer],
        tags=["qa"],
        request=SuggestionCreateSerializer,
        responses={
            200: OpenApiResponse(SuggestionSerializer, description="A repeat within 10 minutes"),
            201: SuggestionSerializer,
            400: QaErrorSerializer,
        },
    )
    def post(self, request: Request) -> Response:
        language = language_of(request)
        body = SuggestionCreateSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        data = body.validated_data
        suggestion, created = services.submit(
            request.user,
            title=data["title"],
            details=data.get("details", ""),
            subject=selectors.subject_by_slug(data.get("subject", "")),
            credit_consent=data.get("credit_consent", False),
            language=language,
        )
        return _no_store(
            Response(
                SuggestionSerializer(suggestion_payload(suggestion, language)).data,
                status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
            )
        )


def _own(request: Request, suggestion_id: int) -> QuestionSuggestion:
    row = (
        QuestionSuggestion.objects.select_related("subject", "question")
        .filter(pk=suggestion_id, user=_user(request))
        .first()
    )
    if row is None:
        raise NotFound("not_found")
    return row


class SuggestionView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="me_question_suggestions_update",
        parameters=[LocaleQuerySerializer],
        tags=["qa"],
        request=SuggestionUpdateSerializer,
        responses={200: SuggestionSerializer, 404: NOT_FOUND, 409: QaErrorSerializer},
    )
    def patch(self, request: Request, suggestion_id: int) -> Response:
        language = language_of(request)
        row = _own(request, suggestion_id)
        body = SuggestionUpdateSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        row = services.set_credit(row, body.validated_data["credit_consent"])
        return _no_store(Response(SuggestionSerializer(suggestion_payload(row, language)).data))


class SuggestionWithdrawView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="me_question_suggestions_withdraw",
        parameters=[LocaleQuerySerializer],
        tags=["qa"],
        request=None,
        responses={200: SuggestionSerializer, 404: NOT_FOUND, 409: QaErrorSerializer},
    )
    def post(self, request: Request, suggestion_id: int) -> Response:
        language = language_of(request)
        _own(request, suggestion_id)
        row = services.withdraw(request.user, suggestion_id)
        return _no_store(Response(SuggestionSerializer(suggestion_payload(row, language)).data))
