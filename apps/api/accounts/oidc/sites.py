"""Allowed sites (the provider's `Client` rows): address rules and look-ups (slice 026g, R9)."""

from __future__ import annotations

from urllib.parse import urlsplit

from allauth.idp.oidc.models import Client
from django.conf import settings

SCOPES = ["openid", "profile", "email"]


class AddressError(ValueError):
    pass


def check_address(url: str) -> str:
    """An exact address (no wildcard, query or fragment); https in production (data-model)."""
    url = url.strip()
    parts = urlsplit(url)
    if not parts.scheme or not parts.hostname or "*" in url:
        raise AddressError(f"{url!r} is not a full address")
    if parts.query or parts.fragment:
        raise AddressError(f"{url!r} must have no query or fragment")
    if parts.scheme != "https" and (parts.scheme != "http" or _production()):
        raise AddressError(f"{url!r} must use https")
    return url


def _production() -> bool:
    return bool(getattr(settings, "MOC_ENFORCE_PROD_CHECKS", False))


def client_for(client_id: str | None) -> Client | None:
    if not client_id:
        return None
    return Client.objects.filter(id=client_id).first()


def site_origin(client: Client) -> str:
    """The site's own address: the origin of its first return address."""
    uris = client.get_redirect_uris()
    if not uris:
        return ""
    parts = urlsplit(uris[0])
    return f"{parts.scheme}://{parts.netloc}"
