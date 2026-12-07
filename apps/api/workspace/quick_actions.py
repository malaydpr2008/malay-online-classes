"""Dashboard quick actions (slice 018c US4, research R7): a registry like `attention`.

Each app registers its own actions from its `wagtail_hooks.py` with the same check its form makes,
so an action shows only to people the form would accept. `url(request)` returns the form's address,
or None to hide the action (not allowed, or the section it creates in doesn't exist yet). Hiding
changes nothing about access: the forms still refuse exactly as before.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

_ATTR = "_workspace_quick_actions"


@dataclass(frozen=True)
class Action:
    key: str
    label: str
    icon: str
    order: int
    url: Callable[[Any], str | None]


@dataclass(frozen=True)
class Shown:
    key: str
    label: str
    icon: str
    url: str


_ACTIONS: dict[str, Action] = {}


def register(
    *, key: str, label: str, icon: str, order: int, url: Callable[[Any], str | None]
) -> None:
    _ACTIONS[key] = Action(key, label, icon, order, url)


def shown(request: Any) -> list[Shown]:
    """The actions this person may use, in order (computed once per request)."""
    cached: list[Shown] | None = getattr(request, _ATTR, None)
    if cached is None:
        cached = []
        if request.user.is_active:
            for action in sorted(_ACTIONS.values(), key=lambda item: item.order):
                url = action.url(request)
                if url:
                    cached.append(Shown(action.key, action.label, action.icon, url))
        setattr(request, _ATTR, cached)
    return cached
