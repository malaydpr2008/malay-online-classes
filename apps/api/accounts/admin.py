"""Admin for accounts: users with role rules, 2FA reset, and read-only audit trails.

`admin.site` is the SecureAdminSite (see admin_site.py), so every page here sits behind the
staff policy. auditlog's own LogEntry admin is already read-only.
"""

from __future__ import annotations

from typing import Any

from allauth.account.adapter import get_adapter
from allauth.core.context import request_context
from allauth.mfa.models import Authenticator
from auditlog.registry import auditlog
from django import forms
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm
from django.contrib.auth.models import Group
from django.db import transaction
from django.db.models import QuerySet
from django.http import HttpRequest

from . import audit, roles
from .models import AuthEvent, ConsentRecord, User

# verified_phone repeats `phone`: the log needs the number once
auditlog.register(
    User, exclude_fields=["password", "last_login", "verified_phone"], m2m_fields={"groups"}
)


class RoleAwareUserChangeForm(UserChangeForm):
    """Groups are roles: the acting user may only add or remove the roles they can assign."""

    request: HttpRequest | None = None

    def clean_groups(self) -> QuerySet[Group]:
        chosen = self.cleaned_data["groups"]
        actor = self.request.user if self.request else None
        if actor is not None and not isinstance(actor, User):
            actor = None  # anonymous never reaches the admin, but stay strict
        before = set(self.instance.groups.all()) if self.instance.pk else set()
        changed = before.symmetric_difference(set(chosen))
        denied = sorted(g.name for g in changed if actor is None or not roles.can_assign(actor, g))
        if denied:
            raise forms.ValidationError(f"You can't change these roles: {', '.join(denied)}.")
        if self.instance.pk and any(g.name == roles.SUPER_ADMIN for g in before - set(chosen)):
            try:
                roles.ensure_not_last_super_admin(self.instance)
            except roles.RoleError as exc:
                raise forms.ValidationError(str(exc)) from exc
        return chosen


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    form = RoleAwareUserChangeForm
    ordering = ("email",)
    list_display = ("email", "full_name", "roles", "is_active", "has_2fa", "date_joined")
    list_filter = ("is_staff", "is_active", "preferred_language", "groups")
    search_fields = ("email", "full_name")
    # staff/superuser flags follow the roles (roles.sync_flags); never edited by hand
    readonly_fields = (
        "is_staff",
        "is_superuser",
        "date_joined",
        "last_login",
        "phone_prompt_later_at",
        "details_note_dismissed_at",
        "phone_verified_at",
    )
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Profile", {"fields": ("full_name", "phone", "preferred_language", "avatar", "bio")}),
        # slice 019: the member's own choices on the welcome card and the /me note (read-only)
        ("Welcome", {"fields": ("phone_prompt_later_at", "details_note_dismissed_at")}),
        ("Telegram", {"fields": ("phone_verified_at",)}),  # slice 020: set by the bot only
        ("Roles", {"fields": ("is_active", "groups", "is_staff", "is_superuser")}),
        ("Dates", {"fields": ("last_login", "date_joined", "deletion_scheduled_for")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "password1", "password2")}),)
    filter_horizontal = ("groups",)
    actions = ("reset_2fa",)

    def get_form(
        self, request: HttpRequest, obj: Any = None, change: bool = False, **kwargs: Any
    ) -> Any:
        # modelform_factory builds a fresh class per call, so this never leaks across requests
        form: Any = super().get_form(request, obj, change=change, **kwargs)
        form.request = request
        return form

    def get_queryset(self, request: HttpRequest) -> QuerySet[User]:
        return super().get_queryset(request).prefetch_related("groups")

    @admin.display(description="Roles")
    def roles(self, obj: User) -> str:
        return ", ".join(sorted(g.name for g in obj.groups.all())) or "—"

    @admin.display(boolean=True, description="2FA")
    def has_2fa(self, obj: User) -> bool:
        return Authenticator.objects.filter(user=obj, type=Authenticator.Type.TOTP).exists()

    @admin.action(description="Reset two-factor authentication")
    def reset_2fa(self, request: HttpRequest, queryset: QuerySet[User]) -> None:
        reset = 0
        for user in queryset:
            with transaction.atomic():
                deleted, _ = Authenticator.objects.filter(user=user).delete()
                if not deleted:
                    continue
                audit.record(AuthEvent.Event.MFA_RESET_BY_ADMIN, target=user, request=request)
            with request_context(request):  # the adapter renders mail from allauth's request
                get_adapter(request).send_mail(
                    "account/email/mfa_reset", user.email, {"user": user}
                )
            reset += 1
        self.message_user(
            request, f"Two-factor authentication reset for {reset} user(s).", messages.SUCCESS
        )


class ReadOnlyAdmin(admin.ModelAdmin):
    """Append-only records: viewable by staff with view permission, never edited here."""

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False


@admin.register(AuthEvent)
class AuthEventAdmin(ReadOnlyAdmin):
    list_display = ("created_at", "event", "actor_label", "target", "ip_address")
    list_filter = ("event",)
    search_fields = ("actor_label", "target__email", "ip_address")
    date_hierarchy = "created_at"
    list_select_related = ("target",)


@admin.register(ConsentRecord)
class ConsentRecordAdmin(ReadOnlyAdmin):
    list_display = (
        "granted_at",
        "user",
        "purpose",
        "action",
        "terms_version",
        "privacy_version",
        "source",
    )
    list_filter = ("purpose", "action", "source", "terms_version")
    search_fields = ("user__email",)
    list_select_related = ("user",)
