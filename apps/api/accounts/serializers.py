"""Self-service account API — specs/001-accounts-auth/contracts/me-api.openapi.yaml."""

from __future__ import annotations

from typing import Any

from allauth.account.models import EmailAddress
from allauth.mfa.models import Authenticator
from rest_framework import serializers

from .models import ConsentRecord, DataExport, User
from .roles import role_names


class MeSerializer(serializers.ModelSerializer):
    email_verified = serializers.SerializerMethodField()
    avatar_url = serializers.SerializerMethodField()
    has_usable_password = serializers.SerializerMethodField()
    mfa_enabled = serializers.SerializerMethodField()
    roles = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "email_verified",
            "full_name",
            "phone",
            "preferred_language",
            "avatar_url",
            "has_usable_password",
            "mfa_enabled",
            "roles",
            "is_staff",
            "date_joined",
        ]
        read_only_fields = fields

    def get_email_verified(self, user: User) -> bool:
        return EmailAddress.objects.filter(
            user=user, email__iexact=user.email, verified=True
        ).exists()

    def get_avatar_url(self, user: User) -> str | None:
        return user.avatar.url if user.avatar else None

    def get_has_usable_password(self, user: User) -> bool:
        return user.has_usable_password()

    def get_mfa_enabled(self, user: User) -> bool:
        return Authenticator.objects.filter(user=user, type=Authenticator.Type.TOTP).exists()

    def get_roles(self, user: User) -> list[str]:
        return role_names(user)


class MeUpdateSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(max_length=150, min_length=1, allow_blank=False)

    class Meta:
        model = User
        fields = ["full_name", "phone", "preferred_language"]

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        # run the model's field validators (E.164 phone, language choices)
        instance = self.instance or User()
        for key, value in attrs.items():
            setattr(instance, key, value)
        return attrs


class AvatarUploadSerializer(serializers.Serializer):
    file = serializers.FileField()


class DataExportSerializer(serializers.ModelSerializer):
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = DataExport
        fields = ["id", "status", "created_at", "expires_at", "download_url"]
        read_only_fields = fields

    def get_download_url(self, export: DataExport) -> str | None:
        if export.status != DataExport.Status.READY or export.is_expired():
            return None
        return f"/api/v1/me/export/{export.id}/download/"


class DeletionScheduledSerializer(serializers.Serializer):
    deletion_scheduled_for = serializers.DateTimeField()


class ConsentRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConsentRecord
        fields = ["purpose", "terms_version", "privacy_version", "source", "granted_at"]
        read_only_fields = fields
