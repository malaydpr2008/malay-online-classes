from __future__ import annotations

from typing import Any

import django_filters  # type: ignore[import-untyped]
from django.db.models import QuerySet
from django.utils import timezone
from wagtail import hooks
from wagtail.admin.filters import WagtailFilterSet
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet

from workspace import quick_actions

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
    search_fields = ["name", "role", "quote"]
    search_backend_name = None  # a plain database filter: the model is not in the search index
    add_to_admin_menu = False


class NavigationMenuViewSet(SnippetViewSet):
    model = NavigationMenu
    icon = "list-ul"
    list_display = ["__str__", "locale"]
    search_fields = ["key"]
    search_backend_name = None  # a plain database filter: the model is not in the search index


class FooterViewSet(SnippetViewSet):
    model = Footer
    icon = "doc-empty"
    list_display = ["__str__", "locale"]


class AnnouncementFilterSet(WagtailFilterSet):
    """Staff think in "now / later / over", not date ranges (018c research R4)."""

    when = django_filters.ChoiceFilter(
        label="Shows",
        method="filter_when",
        empty_label="Any time",
        choices=[("now", "Showing now"), ("scheduled", "Scheduled"), ("ended", "Ended")],
    )

    class Meta:
        model = Announcement
        fields = ["level"]

    def filter_when(self, queryset: QuerySet[Announcement], name: str, value: str) -> Any:
        now = timezone.now()
        if value == "now":
            return queryset.filter(starts_at__lte=now, ends_at__gt=now)
        if value == "scheduled":
            return queryset.filter(starts_at__gt=now)
        if value == "ended":
            return queryset.filter(ends_at__lte=now)
        return queryset


class AnnouncementViewSet(SnippetViewSet):
    model = Announcement
    icon = "warning"
    list_display = ["message", "level", "starts_at", "ends_at", "locale"]
    search_fields = ["message"]
    search_backend_name = None  # a plain database filter: the model is not in the search index
    filterset_class = AnnouncementFilterSet


class SavedBlockViewSet(SnippetViewSet):
    """Saved blocks #39 (slice 018a): edited once, placed on many pages with a chooser."""

    model = SavedBlock
    icon = "doc-empty-inverse"
    menu_label = "Saved blocks"
    menu_name = "saved-blocks"
    add_to_admin_menu = True
    list_display = ["name", "purpose", "locale"]
    search_fields = ["name", "purpose"]  # purpose is free text: "footer" finds footer blocks
    search_backend_name = None  # a plain database filter: the model isn't in the search index


for viewset in (
    TestimonialViewSet,
    NavigationMenuViewSet,
    FooterViewSet,
    AnnouncementViewSet,
    SavedBlockViewSet,
):
    register_snippet(viewset)


# ── Dashboard quick action (slice 018c US4): a standard page under the English home ───────────


def _new_page_url(request: Any) -> str | None:
    from django.urls import reverse

    from .models import HomePage

    home = HomePage.objects.filter(locale__language_code="en").first()
    if home is None or not home.permissions_for_user(request.user).can_add_subpage():
        return None
    return reverse("wagtailadmin_pages:add", args=["cms", "standardpage", home.pk])


quick_actions.register(key="page", label="New page", icon="doc-empty", order=20, url=_new_page_url)
