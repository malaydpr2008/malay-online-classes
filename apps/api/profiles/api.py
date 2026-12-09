"""`/api/v1/me/profile/`: the member's own "More about you" (slice 019 contracts/me-profile.md)."""

from __future__ import annotations

from typing import Any

from django.utils import translation
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.views import AccountWriteThrottle

from . import selectors, services
from .models import ProfileQuestion


class ProfileChoiceSerializer(serializers.Serializer):
    key = serializers.CharField()
    label = serializers.CharField()  # type: ignore[assignment]  # shadows Field.label (typing only)


class ShownIfSerializer(serializers.Serializer):
    question = serializers.CharField()
    choice = serializers.CharField()


class ProfileQuestionSerializer(serializers.Serializer):
    key = serializers.CharField()
    kind = serializers.ChoiceField(choices=ProfileQuestion.Kind.choices)
    label = serializers.CharField()  # type: ignore[assignment]  # shadows Field.label (typing only)
    hint = serializers.CharField(allow_blank=True)
    max_length = serializers.IntegerField(allow_null=True)
    shown_if = ShownIfSerializer(allow_null=True)
    choices = ProfileChoiceSerializer(many=True)


class ProfileSerializer(serializers.Serializer):
    questions = ProfileQuestionSerializer(many=True)
    # question key → text, or the list of choice keys
    answers = serializers.DictField(child=serializers.JSONField())


class ProfileUpdateSerializer(serializers.Serializer):
    # question key → text, list of choice keys, or null/""/[] to clear; only the keys sent change
    answers = serializers.DictField(child=serializers.JSONField(allow_null=True))


def _language(request: Request) -> str:
    wanted = request.query_params.get("lang") or translation.get_language() or "en"
    return "hi" if wanted.startswith("hi") else "en"


def payload(user: Any, language: str) -> dict[str, Any]:
    found = selectors.questions()
    answers = selectors.answers_of(user)
    active = {question.key for question in found}
    return {
        "questions": [
            {
                "key": question.key,
                "kind": question.kind,
                "label": question.label(language),
                "hint": question.hint(language),
                "max_length": question.max_length
                if question.kind == ProfileQuestion.Kind.TEXT
                else None,
                "shown_if": (
                    {"question": question.shown_if.question.key, "choice": question.shown_if.key}
                    if question.shown_if is not None
                    else None
                ),
                "choices": [
                    {"key": choice.key, "label": choice.label}
                    for choice in selectors.choices_for(question, language)
                ],
            }
            for question in found
        ],
        # answers to archived questions stay out of the form (they are in the export, FR-020)
        "answers": {key: value for key, value in answers.items() if key in active},
    }


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get_throttles(self) -> list[Any]:
        return [AccountWriteThrottle()] if self.request.method == "PUT" else []

    @extend_schema(
        operation_id="me_profile_retrieve",
        tags=["me"],
        parameters=[OpenApiParameter("lang", str, enum=["en", "hi"], required=False)],
        responses={200: ProfileSerializer},
    )
    def get(self, request: Request) -> Response:
        return Response(ProfileSerializer(payload(request.user, _language(request))).data)

    @extend_schema(
        operation_id="me_profile_update",
        tags=["me"],
        parameters=[OpenApiParameter("lang", str, enum=["en", "hi"], required=False)],
        request=ProfileUpdateSerializer,
        responses={200: ProfileSerializer},
    )
    def put(self, request: Request) -> Response:
        serializer = ProfileUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        errors = services.save_answers(request.user, serializer.validated_data["answers"])
        if errors:
            return Response({"answers": errors}, status=status.HTTP_400_BAD_REQUEST)
        return Response(ProfileSerializer(payload(request.user, _language(request))).data)
