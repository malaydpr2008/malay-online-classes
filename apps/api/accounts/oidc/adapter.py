"""What another site receives about a member (FR-008, research R5): nothing beyond these claims."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any, Literal

from allauth.account.models import EmailAddress
from allauth.idp.oidc.adapter import DefaultOIDCAdapter
from allauth.idp.oidc.models import Client
from django.conf import settings

CLAIM_KEYS = frozenset({"sub", "email", "email_verified", "name", "picture", "locale"})


class OIDCAdapter(DefaultOIDCAdapter):
    def get_issuer(self) -> str:
        # One fixed issuer, whatever host header or proxy the request came through.
        return str(settings.SITE_URL).rstrip("/")

    def get_claims(
        self,
        purpose: Literal["id_token", "userinfo"],
        user: Any,
        client: Client,
        scopes: Iterable[str],
        email: str | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        scopes = set(scopes)
        claims: dict[str, Any] = {"sub": self.get_user_sub(client, user)}
        if "email" in scopes:
            address = EmailAddress.objects.get_primary(user)
            if address is not None and address.verified:
                claims["email"] = address.email
                claims["email_verified"] = True
        if "profile" in scopes:
            name = user.get_full_name()
            if name:
                claims["name"] = name
            if user.avatar:
                claims["picture"] = str(settings.SITE_URL).rstrip("/") + user.avatar.url
            claims["locale"] = user.preferred_language or "en"
        return claims
