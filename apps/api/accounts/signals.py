"""Signal handlers: role invariants, consent records, audit trail."""

from __future__ import annotations

from typing import Any

from allauth.account.signals import password_changed, password_reset, user_signed_up
from allauth.mfa.signals import authenticator_added
from django.conf import settings
from django.contrib.auth.models import Group
from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.db.models.signals import m2m_changed
from django.dispatch import receiver

from . import audit
from .context import client_ip, current_request
from .models import AuthEvent, ConsentRecord, User
from .roles import SUPER_ADMIN, RoleError, ensure_not_last_super_admin, sync_flags

# ── roles ───────────────────────────────────────────────────────────────────────────────────


def _groups(pk_set: set[int] | None) -> list[Group]:
    return list(Group.objects.filter(pk__in=pk_set or []))


@receiver(m2m_changed, sender=User.groups.through)
def on_groups_changed(
    sender: Any, instance: Any, action: str, reverse: bool, pk_set: set[int] | None, **kwargs: Any
) -> None:
    users: list[User]
    if reverse:  # group.user_set.add(...) — instance is the Group
        users = list(User.objects.filter(pk__in=pk_set or [])) if pk_set else []
        groups = [instance]
    else:
        users = [instance]
        groups = _groups(pk_set)

    if action in ("pre_remove", "pre_clear"):
        for user in users:
            removing_super = (
                action == "pre_clear" and user.groups.filter(name=SUPER_ADMIN).exists()
            ) or any(g.name == SUPER_ADMIN for g in groups)
            if removing_super:
                ensure_not_last_super_admin(user)  # raises RoleError
        if action == "pre_clear" and not reverse:
            # remember what is being cleared, for the audit trail
            instance._cleared_roles = list(instance.groups.values_list("name", flat=True))
        return

    if action in ("post_add", "post_remove", "post_clear"):
        event = (
            AuthEvent.Event.ROLE_GRANTED if action == "post_add" else AuthEvent.Event.ROLE_REVOKED
        )
        names = (
            getattr(instance, "_cleared_roles", [])
            if action == "post_clear" and not reverse
            else [g.name for g in groups]
        )
        for user in users:
            sync_flags(user)
            for name in names:
                audit.record(event, target=user, detail={"role": name})


__all__ = ["RoleError"]

# ── consent ─────────────────────────────────────────────────────────────────────────────────


@receiver(user_signed_up)
def on_signed_up(request: Any, user: User, **kwargs: Any) -> None:
    sociallogin = kwargs.get("sociallogin")
    provider = getattr(getattr(sociallogin, "account", None), "provider", None)
    source = {
        "google": ConsentRecord.Source.GOOGLE,
        "facebook": ConsentRecord.Source.FACEBOOK,
        "dummy": ConsentRecord.Source.DUMMY,
    }.get(provider or "", ConsentRecord.Source.EMAIL_SIGNUP)
    ConsentRecord.objects.create(
        user=user,
        purpose=ConsentRecord.Purpose.ACCOUNT,
        terms_version=settings.LEGAL_TERMS_VERSION,
        privacy_version=settings.LEGAL_PRIVACY_VERSION,
        source=source,
        ip_address=client_ip(request),
        via_site=_via_site(request),
    )


def _via_site(request: Any) -> str:
    """The site whose sign-in started here (set by accounts.oidc.views; slice 026g)."""
    session = getattr(request, "session", None)
    if session is None:
        return ""
    return str(session.pop("oidc_site", "") or "")[:100]


# ── audit trail ─────────────────────────────────────────────────────────────────────────────


@receiver(user_logged_in)
def on_logged_in(sender: Any, request: Any, user: User, **kwargs: Any) -> None:
    if user.is_staff:  # learner logins are not recorded (privacy & volume; data-model.md)
        audit.record(AuthEvent.Event.LOGIN_SUCCEEDED, actor=user, request=request)


@receiver(user_logged_out)
def on_logged_out(sender: Any, request: Any, user: User | None, **kwargs: Any) -> None:
    if user is not None and user.is_staff:
        audit.record(AuthEvent.Event.LOGOUT, actor=user, request=request)


@receiver(user_login_failed)
def on_login_failed(sender: Any, credentials: dict, request: Any = None, **kwargs: Any) -> None:
    email = str(credentials.get("email") or credentials.get("username") or "")[:254]
    known = User.objects.filter(email__iexact=email).first() if email else None
    audit.record(
        AuthEvent.Event.LOGIN_FAILED,
        actor=known,
        label=email,
        request=request or current_request.get(),
    )


@receiver(password_changed)
def on_password_changed(sender: Any, request: Any, user: User, **kwargs: Any) -> None:
    audit.record(AuthEvent.Event.PASSWORD_CHANGED, actor=user, request=request)


@receiver(password_reset)
def on_password_reset(sender: Any, request: Any, user: User, **kwargs: Any) -> None:
    audit.record(AuthEvent.Event.PASSWORD_RESET, actor=user, request=request)


@receiver(authenticator_added)
def on_authenticator_added(
    sender: Any, request: Any, user: User, authenticator: Any, **kwargs: Any
) -> None:
    if authenticator.type == "totp":
        audit.record(AuthEvent.Event.MFA_ENABLED, actor=user, request=request)
