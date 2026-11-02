"""Self-service account API (/api/v1/me/...) — contracts/me-api.openapi.yaml."""

from __future__ import annotations

from typing import Any, cast

from django.core.exceptions import ValidationError as DjangoValidationError
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from .avatars import AvatarTooLarge, InvalidAvatar, process_avatar
from .models import User
from .serializers import AvatarUploadSerializer, MeSerializer, MeUpdateSerializer


class AccountWriteThrottle(UserRateThrottle):
    scope = "account_write"


def _user(request: Request) -> User:
    return cast(User, request.user)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get_throttles(self) -> list[Any]:
        return [AccountWriteThrottle()] if self.request.method == "PATCH" else []

    @extend_schema(operation_id="me_retrieve", tags=["me"], responses={200: MeSerializer})
    def get(self, request: Request) -> Response:
        return Response(MeSerializer(_user(request)).data)

    @extend_schema(
        operation_id="me_partial_update",
        tags=["me"],
        request=MeUpdateSerializer,
        responses={200: MeSerializer},
    )
    def patch(self, request: Request) -> Response:
        user = _user(request)
        serializer = MeUpdateSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        for key, value in serializer.validated_data.items():
            setattr(user, key, value)
        try:
            user.full_clean(exclude=["password", "email", "avatar"])
        except DjangoValidationError as exc:
            fields = set(serializer.validated_data)
            errors = {k: v for k, v in exc.message_dict.items() if k in fields}
            if errors:
                return Response(errors, status=status.HTTP_400_BAD_REQUEST)
        user.save(update_fields=list(serializer.validated_data))
        return Response(MeSerializer(user).data)


class AvatarView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    throttle_classes = [AccountWriteThrottle]

    @extend_schema(
        operation_id="me_avatar_update",
        tags=["me"],
        request={"multipart/form-data": AvatarUploadSerializer},
        responses={200: MeSerializer},
    )
    def put(self, request: Request) -> Response:
        upload = request.FILES.get("file")
        if upload is None:
            return Response({"file": ["Choose an image."]}, status=status.HTTP_400_BAD_REQUEST)
        try:
            content = process_avatar(upload)
        except AvatarTooLarge:
            return Response({"file": ["The image must be 2 MB or smaller."]}, status=413)
        except InvalidAvatar as exc:
            return Response({"file": [str(exc)]}, status=status.HTTP_400_BAD_REQUEST)
        user = _user(request)
        old = user.avatar.name if user.avatar else None
        user.avatar.save(f"avatars/{content.name}", content, save=True)
        if old:
            user.avatar.storage.delete(old)
        return Response(MeSerializer(user).data)

    @extend_schema(operation_id="me_avatar_destroy", tags=["me"], responses={204: None})
    def delete(self, request: Request) -> Response:
        user = _user(request)
        if user.avatar:
            user.avatar.delete(save=True)
        return Response(status=status.HTTP_204_NO_CONTENT)
