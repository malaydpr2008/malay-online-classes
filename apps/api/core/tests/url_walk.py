"""Public GET endpoints under `/api/v1/`, for the no-lost-content guard (slice 018d T060)."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from django.contrib.auth.models import AnonymousUser
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework.request import Request
from rest_framework.test import APIRequestFactory

PREFIX = "api/v1/"


def _walk(patterns: list[Any], prefix: str = "") -> Iterator[tuple[str, URLPattern]]:
    for entry in patterns:
        route = prefix + str(entry.pattern)
        if isinstance(entry, URLResolver):
            yield from _walk(entry.url_patterns, route)
        elif isinstance(entry, URLPattern):
            yield route, entry


def _view_class(pattern: URLPattern) -> Any:
    callback = pattern.callback
    return getattr(callback, "view_class", None) or getattr(callback, "cls", None)


def _anonymous_get(view_class: Any, pattern: URLPattern) -> bool:
    actions = getattr(pattern.callback, "actions", None)
    if actions is not None:
        if "get" not in actions:
            return False
    elif not hasattr(view_class, "get"):
        return False
    view = view_class()
    request = Request(APIRequestFactory().get("/"))
    request.user = AnonymousUser()
    view.request, view.args, view.kwargs = request, (), {}
    view.format_kwarg, view.action = None, (actions or {}).get("get")
    try:
        return all(p.has_permission(request, view) for p in view.get_permissions())
    except Exception:
        return False


def public_get_endpoints() -> dict[str, str]:
    """{url name: route} for every `/api/v1/` view an anonymous visitor may GET."""
    found: dict[str, str] = {}
    for route, pattern in _walk(get_resolver().url_patterns):
        if not route.startswith(PREFIX):
            continue
        view_class = _view_class(pattern)
        if view_class is None or not _anonymous_get(view_class, pattern):
            continue
        found[pattern.name or route] = route
    return found
