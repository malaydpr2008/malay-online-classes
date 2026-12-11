"""The workspace menu, grouped by job (contracts/workspace.md, research R4).

Every existing item keeps its own `is_shown` rule: this module only moves items that the user
already sees under a group, so it can't widen or narrow a permission. An item that isn't named
here stays visible at the end, and `tests/test_menu.py::test_every_item_is_grouped` fails, so
a later slice can't add an ungrouped item by accident.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from wagtail.admin.menu import Menu, MenuItem, SubmenuMenuItem


@dataclass(frozen=True)
class Group:
    name: str
    label: str
    icon: str
    items: tuple[str, ...]  # names of existing top-level items; a submenu's children are lifted


GROUPS = (
    Group(
        "content",
        "Content",
        "doc-full-inverse",
        ("saved-blocks", "images", "documents", "snippets"),  # saved blocks: slice 018a
    ),
    Group("courses", "Courses", "list-ul", ("course-setup", "videos", "youtube-sync")),
    Group("community", "Community", "comment", ("comments-to-review", "suggested-questions")),
    Group(  # slices 021 and 022
        "telegram",
        "Telegram",
        "mail",
        (
            "telegram-posts",
            "telegram-messages",
            "telegram-events",
            "telegram-texts",
            "telegram-automatic",  # slice 023
            "telegram-chats",
            "telegram-requests",
        ),
    ),
)

# The top level, in order. "explorer" (Pages) stays at the top level: its slide-out page tree
# is a sidebar component of its own and can't live inside a submenu (research R4, fallback).
ORDER = (
    "dashboard",
    "explorer",
    "content",
    "courses",
    "blog",  # slice 018: categories and authors (articles are in Pages)
    "community",
    "telegram",
    "vidya-setu",  # slice 024: the owner's page of the institute service
    "donations",
    "reports",
    "settings",
    "help",
)
LABELS = {"snippets": "Menus, footer and more"}
KNOWN = {*ORDER, *(name for group in GROUPS for name in group.items)}


def _children(item: Any, request: Any) -> list[Any]:
    """A submenu contributes its own visible items (one level of nesting is enough)."""
    if isinstance(item, SubmenuMenuItem):
        return sorted(item.menu.menu_items_for_request(request), key=lambda child: child.order)
    return [item]


class _Fixed:
    """A menu item shown with a position and label of ours, without changing the shared instance."""

    def __init__(self, item: Any, order: int, label: str | None = None) -> None:
        self._item, self.order, self.name = item, order, item.name
        self._label = label

    def is_shown(self, request: Any) -> bool:
        return bool(self._item.is_shown(request))

    def render_component(self, request: Any) -> Any:
        component = self._item.render_component(request)
        if self._label and component.label == self._item.label:
            component.label = self._label
        return component

    def __getattr__(self, name: str) -> Any:  # label, url, media, icon_name, …
        return getattr(self._item, name)


def arrange(request: Any, menu_items: list[Any]) -> None:
    """`construct_main_menu`: `menu_items` holds only what this user may see; regroup in place."""
    by_name = {item.name: item for item in menu_items}
    arranged: list[Any] = []
    for group in GROUPS:
        children = [
            child
            for name in group.items
            if name in by_name
            for child in _children(by_name.pop(name), request)
        ]
        if children:
            fixed = [
                _Fixed(child, index, LABELS.get(child.name)) for index, child in enumerate(children)
            ]
            arranged.append(
                SubmenuMenuItem(
                    group.label, Menu(items=fixed), name=group.name, icon_name=group.icon
                )
            )
    arranged.extend(by_name.values())
    position = {name: index for index, name in enumerate(ORDER)}
    ordered = sorted(arranged, key=lambda item: (position.get(item.name, len(ORDER)), item.order))
    menu_items[:] = [_Fixed(item, index) for index, item in enumerate(ordered)]


def dashboard_item() -> MenuItem:
    from django.urls import reverse

    return MenuItem(
        "Dashboard", reverse("wagtailadmin_home"), name="dashboard", icon_name="home", order=0
    )
