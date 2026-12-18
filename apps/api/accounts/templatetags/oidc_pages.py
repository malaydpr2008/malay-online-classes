"""The language of the provider's own pages (sign-out, consent, error): slice 026g, research R7."""

from __future__ import annotations

from typing import Any

from django import template

register = template.Library()


@register.simple_tag(takes_context=True)
def oidc_lang(context: dict[str, Any]) -> str:
    from accounts.oidc.views import request_locale

    request = context.get("request")
    return request_locale(request) if request is not None else "en"
