from __future__ import annotations

from typing import Any

from wagtail import hooks
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet

from .models import Announcement, Footer, NavigationMenu, SavedBlock, Testimonial
from .richtext import CmsPageLinkHandler


@hooks.register("register_rich_text_features")
def locale_aware_page_links(features: Any) -> None:
    # API rich text resolves page links per language (cms/richtext.py)
    features.register_link_type(CmsPageLinkHandler)


@hooks.register("construct_settings_menu")
def hide_user_management(request: Any, menu_items: list[Any]) -> None:
    # users and roles are managed in /admin/ (slice-001 role rules, FR-004)
    menu_items[:] = [item for item in menu_items if item.name not in {"users", "groups"}]


class TestimonialViewSet(SnippetViewSet):
    model = Testimonial
    icon = "openquote"
    list_display = ["name", "role", "locale"]
    add_to_admin_menu = False


class NavigationMenuViewSet(SnippetViewSet):
    model = NavigationMenu
    icon = "list-ul"
    list_display = ["__str__", "locale"]


class FooterViewSet(SnippetViewSet):
    model = Footer
    icon = "doc-empty"
    list_display = ["__str__", "locale"]


class AnnouncementViewSet(SnippetViewSet):
    model = Announcement
    icon = "warning"
    list_display = ["message", "level", "starts_at", "ends_at", "locale"]


class SavedBlockViewSet(SnippetViewSet):
    """Saved blocks #39 (slice 018a): edited once, placed on many pages with a chooser."""

    model = SavedBlock
    icon = "doc-empty-inverse"
    menu_label = "Saved blocks"
    menu_name = "saved-blocks"
    add_to_admin_menu = True
    list_display = ["name", "purpose", "locale"]
    search_fields = ["name"]
    search_backend_name = None  # a plain database filter: the model isn't in the search index


for viewset in (
    TestimonialViewSet,
    NavigationMenuViewSet,
    FooterViewSet,
    AnnouncementViewSet,
    SavedBlockViewSet,
):
    register_snippet(viewset)
