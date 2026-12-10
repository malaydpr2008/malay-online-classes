"""The Telegram link (slice 020, specs/020-telegram-link/data-model.md)."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone
from wagtail.contrib.settings.models import BaseGenericSetting

MANAGE_TELEGRAM = "telegram.manage_telegram"


class TelegramAccount(models.Model):
    """A member's Telegram, connected by pressing Start with their one-time link."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="telegram"
    )
    # Also the private chat's id. Only the member's own data export ever shows it (FR-026).
    tg_user_id = models.BigIntegerField(unique=True)
    first_name = models.CharField(max_length=128, blank=True)
    username = models.CharField(max_length=64, blank=True)
    linked_at = models.DateTimeField(default=timezone.now)
    updates_off_at = models.DateTimeField(null=True, blank=True)
    blocked_at = models.DateTimeField(null=True, blank=True)
    # A number other than the profile's was shared. The number itself is never kept (FR-010).
    phone_mismatch_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Telegram connection"

    def __str__(self) -> str:
        return f"Telegram connection {self.pk}"

    @property
    def can_message(self) -> bool:
        """May we start a message to this person? (FR-013)"""
        return self.updates_off_at is None and self.blocked_at is None and self.user.is_active


class LinkCode(models.Model):
    """A one-time connect link, kept only as a hash (research R3). Deleted when used."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="telegram_code"
    )
    code_hash = models.CharField(max_length=64, unique=True)
    consent_text_version = models.CharField(max_length=16)
    created_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField()

    class Meta:
        verbose_name = "connect code"

    def __str__(self) -> str:
        return f"connect code {self.pk}"


class HandledUpdate(models.Model):
    """What we did with one Telegram update: no person, no text (FR-018). Kept 7 days."""

    class Kind(models.TextChoices):
        START = "start"
        STOP = "stop"
        CONTACT = "contact"
        DISCONNECT = "disconnect"
        HELP = "help"
        BLOCKED = "blocked"
        UNBLOCKED = "unblocked"
        IGNORED = "ignored"

    class Outcome(models.TextChoices):
        OK = "ok"
        EXPIRED = "expired"
        MISMATCH = "mismatch"
        NOT_OWN_CONTACT = "not_own_contact"
        TAKEN = "taken"
        STRANGER = "stranger"
        ERROR = "error"

    update_id = models.BigIntegerField(unique=True)
    kind = models.CharField(max_length=16, choices=Kind.choices, default=Kind.IGNORED)
    outcome = models.CharField(max_length=16, choices=Outcome.choices, default=Outcome.OK)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        verbose_name = "handled update"

    def __str__(self) -> str:
        return f"{self.update_id}: {self.kind} {self.outcome}"


class TelegramSettings(BaseGenericSetting):
    """Edited only on Settings → Telegram (`admin_views.py`)."""

    open_to_members = models.BooleanField(
        "Open to all members",
        default=False,
        help_text="Off: only staff see “Connect Telegram” on the website.",
    )

    class Meta:
        verbose_name = "Telegram"
        default_permissions = ()
        permissions = [("manage_telegram", "Can manage the Telegram bot")]

    def __str__(self) -> str:
        return "Telegram settings"
