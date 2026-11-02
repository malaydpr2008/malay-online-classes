"""Write AuthEvent rows with request metadata (actor, IP, user agent)."""

from __future__ import annotations

from typing import Any

from django.http import HttpRequest

from .context import client_ip, current_request, user_agent
from .models import AuthEvent, User


def record(
    event: str,
    *,
    actor: User | None = None,
    target: User | None = None,
    label: str = "",
    detail: dict[str, Any] | None = None,
    request: HttpRequest | None = None,
) -> AuthEvent:
    request = request or current_request.get()
    user = getattr(request, "user", None) if request is not None else None
    if actor is None and user is not None and user.is_authenticated:
        actor = user
    return AuthEvent.objects.create(
        event=event,
        actor=actor,
        target=target,
        actor_label=label or (actor.email if actor else ""),
        detail=detail or {},
        ip_address=client_ip(request),
        user_agent=user_agent(request),
    )
