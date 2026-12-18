import uuid
from datetime import timedelta
from typing import Any, ClassVar

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.core.exceptions import ValidationError
from django.core.files.storage import FileSystemStorage
from django.core.validators import RegexValidator
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone

from .managers import UserManager, normalize_email

e164_validator = RegexValidator(
    regex=r"^\+[1-9]\d{7,14}$",
    message="Enter the phone number in international format, e.g. +919876543210.",
)


class User(AbstractBaseUser, PermissionsMixin):
    """Platform account. Email is the login; see specs/000-foundation/data-model.md."""

    class Language(models.TextChoices):
        ENGLISH = "en", "English"
        HINDI = "hi", "हिन्दी"

    email = models.EmailField("email address", max_length=254, unique=True)
    full_name = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=20, blank=True, validators=[e164_validator])
    preferred_language = models.CharField(
        max_length=2, choices=Language.choices, default=Language.ENGLISH
    )
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)
    avatar = models.ImageField(upload_to="avatars/", blank=True)
    # Set when the owner asks for deletion (account deactivated); purged after this moment.
    deletion_scheduled_for = models.DateTimeField(null=True, blank=True)
    # Slice 019 (member profiles): a short line about themselves, shown to them and to Admins only.
    bio = models.CharField(max_length=160, blank=True)
    # Set once when the member chooses "Later" on the phone card: never asked again (spec FR-006).
    phone_prompt_later_at = models.DateTimeField(null=True, blank=True)
    # Set once when the member dismisses the "Add more about you" note on /me (FR-014).
    details_note_dismissed_at = models.DateTimeField(null=True, blank=True)
    # Slice 020: the number the member proved by sharing it from Telegram. The mark belongs to that
    # number: however `phone` changes afterwards, `phone_verified` follows (research R5).
    verified_phone = models.CharField(max_length=20, blank=True)
    phone_verified_at = models.DateTimeField(null=True, blank=True)

    objects: ClassVar[UserManager] = UserManager()

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS: ClassVar[list[str]] = []

    class Meta:
        verbose_name = "user"
        verbose_name_plural = "users"
        constraints = [
            models.UniqueConstraint(Lower("email"), name="accounts_user_email_ci_unique"),
        ]

    def __str__(self) -> str:
        return self.email

    def clean(self) -> None:
        super().clean()
        self.email = normalize_email(self.email)
        if self.deletion_scheduled_for and self.is_active:
            raise ValidationError(
                {"deletion_scheduled_for": "An account scheduled for deletion must be inactive."}
            )

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.email = normalize_email(self.email)
        super().save(*args, **kwargs)

    @property
    def ask_phone(self) -> bool:
        """The welcome card asks for a phone: none given, "Later" never chosen (019 research R2)."""
        return not self.phone and self.phone_prompt_later_at is None

    @property
    def phone_verified(self) -> bool:
        return bool(self.phone) and self.phone == self.verified_phone

    def get_full_name(self) -> str:
        return self.full_name or self.email

    def get_short_name(self) -> str:
        return (self.full_name.split(" ")[0] if self.full_name else "") or self.email


# ── Slice 001: consent, audit, data export ─────────────────────────────────────────────────


class AppendOnlyError(RuntimeError):
    """Raised when code tries to change or delete an append-only record."""


class AppendOnlyQuerySet(models.QuerySet):
    def update(self, **kwargs: Any) -> int:
        raise AppendOnlyError(f"{self.model.__name__} is append-only")

    def delete(self) -> tuple[int, dict[str, int]]:
        raise AppendOnlyError(f"{self.model.__name__} is append-only")


class AppendOnlyModel(models.Model):
    """Rows can be created, never updated or deleted by application code.

    Database cascades (removing a user's personal data) still apply; they bypass these hooks.
    """

    objects = AppendOnlyQuerySet.as_manager()

    class Meta:
        abstract = True

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk is not None and not self._state.adding:
            raise AppendOnlyError(f"{type(self).__name__} is append-only")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise AppendOnlyError(f"{type(self).__name__} is append-only")


class ConsentRecord(AppendOnlyModel):
    """DPDP consent evidence: which notice versions the user accepted, when and from where."""

    class Purpose(models.TextChoices):
        ACCOUNT = "account", "Account (terms & privacy)"
        TELEGRAM_UPDATES = "telegram_updates", "Updates on Telegram"  # slice 020

    class Action(models.TextChoices):
        GIVEN = "given", "Given"
        WITHDRAWN = "withdrawn", "Withdrawn"

    class Source(models.TextChoices):
        EMAIL_SIGNUP = "email_signup", "Email sign-up"
        GOOGLE = "google", "Google"
        FACEBOOK = "facebook", "Facebook"
        DUMMY = "dummy", "Dummy (tests)"
        TELEGRAM = "telegram", "Telegram bot"
        WEBSITE = "website", "Website"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="consents"
    )
    purpose = models.CharField(max_length=32, choices=Purpose.choices)
    # A withdrawal is a row of its own, so the history stays complete (slice 020 R6)
    action = models.CharField(max_length=10, choices=Action.choices, default=Action.GIVEN)
    # Version of the purpose's own consent text, where it has one
    text_version = models.CharField(max_length=16, blank=True)
    terms_version = models.CharField(max_length=16)
    privacy_version = models.CharField(max_length=16)
    source = models.CharField(max_length=16, choices=Source.choices)
    granted_at = models.DateTimeField(default=timezone.now)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    # The other site whose sign-in made this account (slice 026g); empty on the main site
    via_site = models.CharField(max_length=100, blank=True, default="")

    class Meta:
        ordering = ["-granted_at"]

    def __str__(self) -> str:
        return f"{self.purpose} v{self.terms_version}/{self.privacy_version} ({self.source})"


class AuthEvent(AppendOnlyModel):
    """Append-only audit trail of authentication and account-security events."""

    class Event(models.TextChoices):
        LOGIN_SUCCEEDED = "login_succeeded"
        LOGIN_FAILED = "login_failed"
        LOGOUT = "logout"
        MFA_ENABLED = "mfa_enabled"
        MFA_FAILED = "mfa_failed"
        MFA_RESET_BY_ADMIN = "mfa_reset_by_admin"
        PASSWORD_CHANGED = "password_changed"  # noqa: S105  (event name, not a secret)
        PASSWORD_RESET = "password_reset"  # noqa: S105
        DELETION_REQUESTED = "deletion_requested"
        DELETION_CANCELLED = "deletion_cancelled"
        DELETION_COMPLETED = "deletion_completed"
        ROLE_GRANTED = "role_granted"
        ROLE_REVOKED = "role_revoked"
        LEARNER_VIEWED = "learner_viewed"  # a staff look-up in the workspace (slice 015)
        REPORT_EXPORTED = "report_exported"  # a staff download of a report (slice 015)

    event = models.CharField(max_length=32, choices=Event.choices, db_index=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="auth_events",
    )
    target = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    actor_label = models.CharField(max_length=254, blank=True)
    detail = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=512, blank=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.event} {self.actor_label}"

    @classmethod
    def anonymise_actor_label(cls, old_label: str, new_label: str) -> int:
        """The one sanctioned rewrite: replace a purged user's email in past entries."""
        return models.QuerySet(cls).filter(actor_label=old_label).update(actor_label=new_label)


def exports_storage() -> FileSystemStorage:
    """Private storage for data exports (not under /media). A callable, so migrations stay
    environment-independent (no absolute paths baked in)."""
    return FileSystemStorage(location=settings.EXPORTS_ROOT)


class DataExport(models.Model):
    """A user's "download my data" request (DPDP right of access)."""

    class Status(models.TextChoices):
        PENDING = "pending"
        READY = "ready"
        FAILED = "failed"

    TTL = timedelta(hours=24)

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="data_exports"
    )
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.PENDING)
    file = models.FileField(storage=exports_storage, upload_to="", blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"export {self.id} ({self.status})"

    def mark_ready(self, name: str) -> None:
        self.file.name = name
        self.status = self.Status.READY
        self.expires_at = timezone.now() + self.TTL
        self.save(update_fields=["file", "status", "expires_at"])

    def is_expired(self) -> bool:
        return self.expires_at is not None and self.expires_at <= timezone.now()
