"""allauth adapters: async bilingual mail, deletion cancel on sign-in, encrypted TOTP, session."""

from __future__ import annotations

import logging
import re
from typing import Any

from allauth.account.adapter import DefaultAccountAdapter
from allauth.headless.adapter import DefaultHeadlessAdapter
from allauth.mfa.adapter import DefaultMFAAdapter
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from cryptography.fernet import Fernet
from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.utils import translation

from . import audit
from .models import AuthEvent, User
from .roles import role_names


def _language_for(email: str | list[str]) -> str:
    """Users get mail in their preferred language; new sign-ups in the request language."""
    address = email[0] if isinstance(email, list) else email
    user = User.objects.filter(email__iexact=address).only("preferred_language").first()
    if user is not None:
        return user.preferred_language
    return "hi" if (translation.get_language() or "").startswith("hi") else "en"


social_log = logging.getLogger("accounts.social")
# A provider's own short error word in a refused token exchange,
# e.g. {"error": "invalid_client"} from Google.
_PROVIDER_ERROR = re.compile(r'"error"\s*:\s*"([a-z_]{1,40})"')


def _six_digit_code() -> str:
    import secrets

    return f"{secrets.randbelow(1_000_000):06d}"


class AccountAdapter(DefaultAccountAdapter):
    # 6-digit numeric codes (spec FR-002): easy to type on a phone keypad, `one-time-code` friendly.
    def generate_email_verification_code(self) -> str:
        return _six_digit_code()

    def generate_password_reset_code(self) -> str:
        return _six_digit_code()

    def generate_login_code(self) -> str:
        # The same 6 digits as the other codes (slice 026g, Q4)
        return _six_digit_code()

    def render_mail(
        self,
        template_prefix: str,
        email: str | list[str],
        context: dict[str, Any],
        headers: dict[str, str] | None = None,
    ) -> Any:
        with translation.override(_language_for(email)):
            return super().render_mail(template_prefix, email, context, headers)

    def send_mail(self, template_prefix: str, email: str, context: dict) -> None:
        # Render now (request context available), deliver from Celery (SMTP never blocks a request).
        from allauth.core import context as allauth_context
        from django.contrib.sites.shortcuts import get_current_site

        request = allauth_context.request
        ctx = {"request": request, "email": email, "current_site": get_current_site(request)}
        ctx.update(context)
        msg = self.render_mail(template_prefix, email, ctx)
        html = next(
            (content for content, mime in getattr(msg, "alternatives", []) if mime == "text/html"),
            None,
        )
        from .tasks import send_email

        send_email.delay(
            subject=msg.subject,
            body=msg.body,
            to=list(msg.to),
            from_email=msg.from_email,
            html=html,
        )

    def pre_login(self, request: HttpRequest, user: Any, **kwargs: Any) -> HttpResponse | None:
        # Signing in during the 30-day grace period cancels a requested deletion (spec US5).
        if not user.is_active and getattr(user, "deletion_scheduled_for", None):
            user.is_active = True
            user.deletion_scheduled_for = None
            user.save(update_fields=["is_active", "deletion_scheduled_for"])
            audit.record(AuthEvent.Event.DELETION_CANCELLED, actor=user, request=request)
            self.send_mail("account/email/deletion_cancelled", user.email, {"user": user})
        return super().pre_login(request, user, **kwargs)


class SocialAccountAdapter(DefaultSocialAccountAdapter):
    def on_authentication_error(
        self,
        request: HttpRequest,
        provider: Any,
        error: str | None = None,
        exception: BaseException | None = None,
        extra_context: dict | None = None,
    ) -> None:
        """One console line per failed provider sign-in (home-cloud R21).

        Only the provider, allauth's error word, the exception's class and the provider's own
        short error word (e.g. ``invalid_client``). Never the ``code``, the ``state`` (it is in
        extra_context), tokens or secrets: the exception text is only searched for that one
        word, never logged.
        """
        provider_error = None
        if exception is not None:
            found = _PROVIDER_ERROR.search(str(exception)[:4000])
            provider_error = found.group(1) if found else None
        social_log.log(
            logging.INFO if error == "cancelled" else logging.WARNING,
            "social sign-in failed: provider=%s error=%s exception=%s provider_error=%s",
            getattr(provider, "id", None) or "?",
            error or "unknown",
            type(exception).__name__ if exception is not None else "-",
            provider_error or "-",
        )
        super().on_authentication_error(
            request, provider, error=error, exception=exception, extra_context=extra_context
        )

    KEEP_EXTRA = (
        "id",
        "sub",
        "email",
        "name",
        "given_name",
        "family_name",
        "picture",
        "first_name",
    )

    def populate_user(self, request: HttpRequest, sociallogin: Any, data: dict) -> Any:
        user = super().populate_user(request, sociallogin, data)
        name = data.get("name") or " ".join(
            part for part in (data.get("first_name"), data.get("last_name")) if part
        )
        if name and not user.full_name:
            user.full_name = name[:150]
        if (translation.get_language() or "").startswith("hi"):
            user.preferred_language = "hi"
        # Data minimisation: keep only what we show or need to match the account.
        extra = sociallogin.account.extra_data or {}
        sociallogin.account.extra_data = {k: v for k, v in extra.items() if k in self.KEEP_EXTRA}
        return user


class MFAAdapter(DefaultMFAAdapter):
    """TOTP secrets are stored Fernet-encrypted (key: MFA_ENCRYPTION_KEY)."""

    def _fernet(self) -> Fernet:
        return Fernet(settings.MFA_ENCRYPTION_KEY.encode())

    def encrypt(self, text: str) -> str:
        return self._fernet().encrypt(text.encode()).decode()

    def decrypt(self, encrypted_text: str) -> str:
        return self._fernet().decrypt(encrypted_text.encode()).decode()

    def can_delete_authenticator(self, authenticator: Any) -> bool:
        # 2FA is mandatory for staff (FR-016); only an admin's "reset 2FA" action removes it
        return not (authenticator.type == "totp" and authenticator.user.is_staff)


class HeadlessAdapter(DefaultHeadlessAdapter):
    def serialize_user(self, user: Any) -> dict[str, Any]:
        data = super().serialize_user(user)
        data.update(
            {
                "full_name": user.full_name,
                "preferred_language": user.preferred_language,
                "avatar_url": user.avatar.url if user.avatar else None,
                "is_staff": user.is_staff,
                "roles": role_names(user),
            }
        )
        return data
