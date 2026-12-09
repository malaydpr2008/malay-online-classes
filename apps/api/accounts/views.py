"""Self-service account API (/api/v1/me/...) — contracts/me-api.openapi.yaml."""

from __future__ import annotations

from typing import Any, cast

from allauth.account.adapter import get_adapter
from allauth.account.internal.flows.reauthentication import did_recently_reauthenticate
from allauth.core.context import request_context
from django.contrib.auth import logout
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.http import FileResponse, Http404
from django.urls import reverse
from django.utils import timezone
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import serializers, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle, UserRateThrottle
from rest_framework.views import APIView
from wagtail.models import Page

from . import audit, privacy, roles
from .avatars import AvatarTooLarge, InvalidAvatar, process_avatar
from .models import AuthEvent, ConsentRecord, DataExport, User
from .serializers import (
    AvatarUploadSerializer,
    ConsentRecordSerializer,
    DataExportSerializer,
    DeletionScheduledSerializer,
    MeSerializer,
    MeUpdateSerializer,
    PromptSerializer,
)
from .tasks import build_export


class AccountWriteThrottle(UserRateThrottle):
    scope = "account_write"


class AccountExportThrottle(UserRateThrottle):
    scope = "account_export"


def _user(request: Request) -> User:
    return cast(User, request.user)


class SessionUserSerializer(serializers.Serializer):
    full_name = serializers.CharField(allow_blank=True)
    email = serializers.EmailField()
    avatar_url = serializers.CharField(allow_null=True)
    # may open the admin workspace (018b FR-001): the website's admin links depend on it, nothing
    # else
    can_admin = serializers.BooleanField()
    # slice 019: show the "Add your phone number" card (no phone, "Later" never chosen)
    ask_phone = serializers.BooleanField()


class SessionSerializer(serializers.Serializer):
    user = SessionUserSerializer(allow_null=True)


class SessionView(APIView):
    """Who is signed in, for the site header (003a): 200 with `user: null` for visitors.

    allauth's session endpoint answers 401 for anonymous visitors, which every page view logged as a
    browser console error; this one is the header's cheap, always-200 check. Never cached.
    """

    permission_classes = [AllowAny]

    @extend_schema(operation_id="me_session", responses={200: SessionSerializer})
    def get(self, request: Request) -> Response:
        user = request.user if request.user.is_authenticated else None
        payload = {
            "user": {
                "full_name": user.full_name,
                "email": user.email,
                "avatar_url": user.avatar.url if user.avatar else None,
                "can_admin": user.has_perm("wagtailadmin.access_admin"),
                "ask_phone": user.ask_phone,
            }
            if user is not None
            else None
        }
        response = Response(SessionSerializer(payload).data)
        response["Cache-Control"] = "private, no-store"
        return response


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


class PromptView(APIView):
    """The member's answer to a gentle prompt (slice 019): "Later" on the phone card (final:
    never asked again, FR-006) or the "Add more about you" note dismissed (FR-014). Idempotent:
    the first time is kept."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [AccountWriteThrottle]

    FIELDS = {"phone_later": "phone_prompt_later_at", "details_note": "details_note_dismissed_at"}

    @extend_schema(
        operation_id="me_prompts_create",
        tags=["me"],
        request=PromptSerializer,
        responses={204: OpenApiResponse(description="Recorded")},
    )
    def post(self, request: Request) -> Response:
        serializer = PromptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        field = self.FIELDS[serializer.validated_data["prompt"]]
        user = _user(request)
        if getattr(user, field) is None:
            setattr(user, field, timezone.now())
            user.save(update_fields=[field])
        return Response(status=status.HTTP_204_NO_CONTENT)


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


# ── privacy (US5): consent history, data export, account deletion ─────────────────────────


class ConsentListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="me_consents_list",
        tags=["me"],
        responses={200: ConsentRecordSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        records = ConsentRecord.objects.filter(user=_user(request))
        return Response(ConsentRecordSerializer(records, many=True).data)


class ExportCreateView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [AccountExportThrottle]

    @extend_schema(
        operation_id="me_export_create",
        tags=["me"],
        request=None,
        responses={202: DataExportSerializer, 429: OpenApiResponse(description="Max 3 per day")},
    )
    def post(self, request: Request) -> Response:
        export = DataExport.objects.create(user=_user(request))
        transaction.on_commit(lambda: build_export.delay(str(export.pk)))
        return Response(DataExportSerializer(export).data, status=status.HTTP_202_ACCEPTED)


def _own_export(request: Request, export_id: str) -> DataExport:
    export = DataExport.objects.filter(pk=export_id, user=_user(request)).first()
    if export is None:
        raise Http404
    return export


class ExportDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="me_export_retrieve", tags=["me"], responses={200: DataExportSerializer}
    )
    def get(self, request: Request, id: str) -> Response:  # "id" as in the contract
        return Response(DataExportSerializer(_own_export(request, id)).data)


class ExportDownloadView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="me_export_download",
        tags=["me"],
        responses={(200, "application/json"): OpenApiResponse(description="JSON file attachment")},
    )
    def get(self, request: Request, id: str) -> FileResponse:  # "id" as in the contract
        export = _own_export(request, id)
        if export.status != DataExport.Status.READY or export.is_expired() or not export.file:
            raise Http404
        filename = f"malay-online-classes-data-{export.created_at:%Y-%m-%d}.json"
        return FileResponse(
            export.file.open("rb"),
            as_attachment=True,
            filename=filename,
            content_type="application/json",
        )


class DeletionView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="me_deletion_create",
        tags=["me"],
        request=None,
        description="Requires a recent re-authentication (allauth reauthenticate, ≤ 5 min).",
        responses={
            202: DeletionScheduledSerializer,
            403: OpenApiResponse(description="Re-authentication required"),
            409: OpenApiResponse(description="Staff with roles cannot self-delete"),
        },
    )
    def post(self, request: Request) -> Response:
        user = _user(request)
        if user.is_staff or roles.holds_staff_role(user):
            return Response(
                {
                    "detail": "Staff accounts can't be deleted here; an admin must remove roles.",
                    "code": "staff_cannot_self_delete",
                },
                status=status.HTTP_409_CONFLICT,
            )
        django_request = request._request
        if not did_recently_reauthenticate(django_request):
            return Response(
                {"detail": "Confirm it's you first.", "code": "reauthentication_required"},
                status=status.HTTP_403_FORBIDDEN,
            )
        user.is_active = False
        user.deletion_scheduled_for = timezone.now() + privacy.deletion_grace()
        user.save(update_fields=["is_active", "deletion_scheduled_for"])
        audit.record(AuthEvent.Event.DELETION_REQUESTED, actor=user, request=django_request)
        with request_context(django_request):
            get_adapter(django_request).send_mail(
                "account/email/deletion_scheduled",
                user.email,
                # the Indian date (TIME_ZONE), not UTC: 00:00-05:30 IST would name the day before
                {"user": user, "date": timezone.localtime(user.deletion_scheduled_for).date()},
            )
        logout(django_request)
        data = DeletionScheduledSerializer(
            {"deletion_scheduled_for": user.deletion_scheduled_for}
        ).data
        return Response(data, status=status.HTTP_202_ACCEPTED)


class EditLinkSerializer(serializers.Serializer):
    edit_url = serializers.CharField()


class PageEditLinkView(APIView):
    """The admin editor's address of one page, for people who may edit it (018b, research R4).

    The website's shell script asks this only for signed-in people who may open the admin, to show
    "Edit this page". Wagtail's own page permissions decide; every refusal (anonymous, no admin
    access, unknown page, may not edit) is the same 404, so the answer reveals nothing.
    """

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "edit_link"

    @extend_schema(
        operation_id="me_page_edit_link",
        responses={200: EditLinkSerializer, 404: OpenApiResponse(description="Not found")},
    )
    def get(self, request: Request, page_id: int) -> Response:
        user = request.user
        page = Page.objects.filter(pk=page_id).first() if user.is_authenticated else None
        if (
            page is None
            or not user.has_perm("wagtailadmin.access_admin")
            or not page.permissions_for_user(user).can_edit()
        ):
            raise Http404
        response = Response({"edit_url": reverse("wagtailadmin_pages:edit", args=[page.pk])})
        response["Cache-Control"] = "private, no-store"
        return response
