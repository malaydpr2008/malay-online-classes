"""`/api/v1/me/telegram/` and the webhook (contracts/me-telegram.md, contracts/bot.md)."""

from __future__ import annotations

import json
from typing import Any, cast

from django.http import Http404, HttpRequest, HttpResponse, JsonResponse
from django.utils.crypto import constant_time_compare
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.models import User
from accounts.views import AccountWriteThrottle

from . import access, joining, linking, updates
from .models import TelegramAccount

SECRET_HEADER = "X-Telegram-Bot-Api-Secret-Token"  # noqa: S105  (a header's name)


@csrf_exempt
@require_POST
def webhook(request: HttpRequest) -> HttpResponse:
    """Telegram's calls. Plain Django, outside the OpenAPI schema: no client of ours uses it."""
    if not access.configured():
        raise Http404
    if not constant_time_compare(request.headers.get(SECRET_HEADER, ""), access.webhook_secret()):
        return HttpResponse(status=403)
    try:
        update = json.loads(request.body)
        int(update["update_id"])
    except (ValueError, KeyError, TypeError):
        return HttpResponse(status=200)  # nothing a repeat would improve
    answer = updates.receive(update)
    if answer is not None:  # Telegram does this at once: quicker than a call of our own (022 R5)
        return JsonResponse(answer)
    return HttpResponse(status=200)


class TelegramStateSerializer(serializers.Serializer):
    connected = serializers.BooleanField()
    name = serializers.CharField(allow_null=True)
    username = serializers.CharField(allow_null=True)
    updates = serializers.BooleanField(allow_null=True)
    blocked = serializers.BooleanField(allow_null=True)
    phone = serializers.ChoiceField(choices=["verified", "not_shared", "mismatch"], allow_null=True)
    linked_at = serializers.DateTimeField(allow_null=True)


class TelegramUpdateSerializer(serializers.Serializer):
    updates = serializers.BooleanField()


class TelegramCodeRequestSerializer(serializers.Serializer):
    consent = serializers.BooleanField()

    def validate_consent(self, value: bool) -> bool:
        if not value:
            raise serializers.ValidationError("Agree to updates on Telegram first.")
        return value


class TelegramCodeSerializer(serializers.Serializer):
    url = serializers.URLField()
    expires_at = serializers.DateTimeField()


def _state(user: User, account: TelegramAccount | None) -> dict[str, Any]:
    if account is None:
        fields = ("name", "username", "updates", "blocked", "phone", "linked_at")
        return {"connected": False, **dict.fromkeys(fields)}
    phone = "mismatch" if account.phone_mismatch_at else "not_shared"
    if user.phone_verified:
        phone = "verified"
    return {
        "connected": True,
        "name": account.first_name,
        "username": account.username,
        "updates": account.updates_off_at is None,
        "blocked": account.blocked_at is not None,
        "phone": phone,
        "linked_at": account.linked_at,
    }


def _account(user: User) -> TelegramAccount | None:
    return TelegramAccount.objects.select_related("user").filter(user=user).first()


def _answer(user: User, account: TelegramAccount | None) -> Response:
    response = Response(TelegramStateSerializer(_state(user, account)).data)
    response["Cache-Control"] = "private, no-store"
    return response


class TelegramView(APIView):
    """The member's connection: read it, switch updates, disconnect."""

    permission_classes = [IsAuthenticated]

    def get_throttles(self) -> list[Any]:
        return [] if self.request.method == "GET" else [AccountWriteThrottle()]

    @extend_schema(
        operation_id="me_telegram_retrieve",
        tags=["me"],
        responses={200: TelegramStateSerializer, 404: OpenApiResponse(description="Not available")},
    )
    def get(self, request: Request) -> Response:
        user = cast(User, request.user)
        if not access.shown_to(user):
            raise Http404
        return _answer(user, _account(user))

    @extend_schema(
        operation_id="me_telegram_update",
        tags=["me"],
        request=TelegramUpdateSerializer,
        responses={200: TelegramStateSerializer, 409: OpenApiResponse(description="Not connected")},
    )
    def patch(self, request: Request) -> Response:
        user = cast(User, request.user)
        serializer = TelegramUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        account = _account(user)
        if account is None:
            return Response({"code": "not_connected"}, status=status.HTTP_409_CONFLICT)
        linking.set_updates(
            account, on=serializer.validated_data["updates"], source=linking.Source.WEBSITE
        )
        return _answer(user, _account(user))

    @extend_schema(operation_id="me_telegram_destroy", tags=["me"], responses={204: None})
    def delete(self, request: Request) -> Response:
        account = _account(cast(User, request.user))
        if account is not None:
            linking.disconnect(account, source=linking.Source.WEBSITE)
        return Response(status=status.HTTP_204_NO_CONTENT)


class TelegramGroupSerializer(serializers.Serializer):
    title = serializers.CharField()
    kind = serializers.ChoiceField(choices=["group", "channel"])
    joining = serializers.ChoiceField(choices=["approval", "open"])
    state = serializers.ChoiceField(choices=["none", "waiting", "in"])
    url = serializers.URLField()


class TelegramGroupsView(APIView):
    """The groups and channels this member may join (slice 021, contracts/me-telegram-groups.md)."""

    permission_classes = [IsAuthenticated]
    pagination_class = None

    @extend_schema(
        operation_id="me_telegram_groups_list",
        tags=["me"],
        responses={
            200: TelegramGroupSerializer(many=True),
            404: OpenApiResponse(description="Not available"),
        },
    )
    def get(self, request: Request) -> Response:
        user = cast(User, request.user)
        if not access.shown_to(user):
            raise Http404
        rows = [
            {
                "title": found.chat.title,
                "kind": "channel" if found.chat.is_channel else "group",
                "joining": found.chat.join_mode,
                "state": found.state,
                "url": found.chat.invite_link,
            }
            for found in joining.groups_for(user)
        ]
        response = Response(TelegramGroupSerializer(rows, many=True).data)
        response["Cache-Control"] = "private, no-store"
        return response


class TelegramCodeView(APIView):
    """A one-time link that opens the bot; needs the member's tick (FR-004)."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "telegram_code"

    @extend_schema(
        operation_id="me_telegram_code_create",
        tags=["me"],
        request=TelegramCodeRequestSerializer,
        responses={
            201: TelegramCodeSerializer,
            404: OpenApiResponse(description="Not available"),
            409: OpenApiResponse(description="Already connected"),
        },
    )
    def post(self, request: Request) -> Response:
        user = cast(User, request.user)
        if not access.available_to(user):
            raise Http404
        serializer = TelegramCodeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if _account(user) is not None:
            return Response({"code": "already_connected"}, status=status.HTTP_409_CONFLICT)
        url, expires_at = linking.new_link(user)
        body = TelegramCodeSerializer({"url": url, "expires_at": expires_at}).data
        response = Response(body, status=status.HTTP_201_CREATED)
        response["Cache-Control"] = "private, no-store"
        return response
