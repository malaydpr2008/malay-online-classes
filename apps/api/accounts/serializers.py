"""Self-service account API — specs/001-accounts-auth/contracts/me-api.openapi.yaml."""

from __future__ import annotations

from typing import Any

from allauth.account.models import EmailAddress
from allauth.mfa.models import Authenticator
from rest_framework import serializers

from .models import ConsentRecord, DataExport, User
from .phones import normalize as normalize_phone
from .roles import role_names


class MeSerializer(serializers.ModelSerializer):
    email_verified = serializers.SerializerMethodField()
    avatar_url = serializers.SerializerMethodField()
    has_usable_password = serializers.SerializerMethodField()
    mfa_enabled = serializers.SerializerMethodField()
    roles = serializers.SerializerMethodField()
    # slice 019: the member's own choices on the welcome card and the /me note
    phone_prompt_later = serializers.SerializerMethodField()
    details_note_dismissed = serializers.SerializerMethodField()
    # slice 020: the phone was proven from Telegram; this member may connect Telegram
    phone_verified = serializers.SerializerMethodField()
    telegram_available = serializers.SerializerMethodField()
    # slice 024: this member may open an institute, or belongs to one
    setu_available = serializers.SerializerMethodField()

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
            "bio",
            "phone_prompt_later",
            "details_note_dismissed",
            "phone_verified",
            "telegram_available",
            "setu_available",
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

    def get_phone_prompt_later(self, user: User) -> bool:
        return user.phone_prompt_later_at is not None

    def get_details_note_dismissed(self, user: User) -> bool:
        return user.details_note_dismissed_at is not None

    def get_phone_verified(self, user: User) -> bool:
        return user.phone_verified

    def get_telegram_available(self, user: User) -> bool:
        from telegram.access import shown_to  # lazy: accounts loads before telegram

        return shown_to(user)

    def get_setu_available(self, user: User) -> bool:
        from setu.access import shown_to  # lazy: accounts loads before setu

        return shown_to(user)


class MeUpdateSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(max_length=150, min_length=1, allow_blank=False)
    # declared (not copied from the model) so the E.164 validator runs after `validate_phone`
    # has turned an Indian-style number into E.164 (slice 019 research R3); the view's
    # `full_clean` applies the model validator to the result.
    phone = serializers.CharField(max_length=32, allow_blank=True, required=False)

    class Meta:
        model = User
        fields = ["full_name", "phone", "preferred_language", "bio"]

    def validate_phone(self, value: str) -> str:
        # typed the Indian way (spaces, leading 0, no +91) → E.164; the model validator decides
        return normalize_phone(value)

    def validate_bio(self, value: str) -> str:
        return value.strip()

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
        fields = [
            "purpose",
            "action",
            "text_version",
            "terms_version",
            "privacy_version",
            "source",
            "granted_at",
        ]
        read_only_fields = fields


class PromptSerializer(serializers.Serializer):
    """A member's answer to one of the gentle prompts (slice 019): "Later" on the phone card, or the
    "Add more about you" note dismissed. The first time is kept."""

    prompt = serializers.ChoiceField(choices=["phone_later", "details_note"])
