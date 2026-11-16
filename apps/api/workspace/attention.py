""" "Needs your attention": one registry of the kinds of waiting work (contracts/workspace.md).

Each app that owns a queue registers its kind from its own `wagtail_hooks.py`, built on its own
selector and permission policy, so the dashboard and the menu can never disagree with the queue.
Counts are read once per request and shared by the menu labels and the dashboard.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

_ATTR = "_workspace_attention"


@dataclass(frozen=True)
class Kind:
    key: str
    label: str
    icon: str
    order: int
    count: Callable[[Any], int]
    allowed: Callable[[Any], bool]
    url: Callable[[], str]


@dataclass(frozen=True)
class Item:
    key: str
    label: str
    icon: str
    count: int
    url: str


_KINDS: dict[str, Kind] = {}


def register(
    *,
    key: str,
    label: str,
    icon: str,
    order: int,
    count: Callable[[Any], int],
    allowed: Callable[[Any], bool],
    url: Callable[[], str],
) -> None:
    """`count(user)`: only what that user may act on. `url()`: the queue's waiting items."""
    _KINDS[key] = Kind(key, label, icon, order, count, allowed, url)


def kinds() -> list[Kind]:
    return sorted(_KINDS.values(), key=lambda kind: kind.order)


def counts(request: Any) -> dict[str, int]:
    """Kind → waiting count, only for the kinds this user may act on (zero counts included)."""
    cached: dict[str, int] | None = getattr(request, _ATTR, None)
    if cached is None:
        user = request.user
        cached = {kind.key: kind.count(user) for kind in kinds() if kind.allowed(user)}
        setattr(request, _ATTR, cached)
    return cached


def count(request: Any, key: str) -> int:
    return counts(request).get(key, 0)


def items(request: Any) -> list[Item]:
    """The entries to show: allowed kinds with something waiting, in order."""
    found = counts(request)
    return [
        Item(kind.key, kind.label, kind.icon, found[kind.key], kind.url())
        for kind in kinds()
        if found.get(kind.key)
    ]


def can_act(request: Any) -> bool:
    """False for staff with no queue at all (their dashboard has no attention block)."""
    return bool(counts(request))
