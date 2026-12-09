"""Addresses of content in either language (slice 018d, research R3 and R6).

An item's address is locale-free (`/about`, `/legal/privacy`); the web adds `/hi`. It is built from
the item's *lead* versions, segment by segment: the parent item's address plus the slug of the
item's lead version (the live English version, else the live one). So an English page keeps the
address it always had, and a page written only in Hindi gets one under its parent's address, even
when its Hindi parent's own slug differs from the English parent's.

`resolve(path)` walks the same way from the homes, through live versions only, so a page is found
only while every ancestor in its own language tree is live (017 FR-019, in both languages).

`clash()` finds a different item that already uses an address, so the admin can refuse it.
"""

from __future__ import annotations

from typing import Any, cast

from django.db.models import Q
from wagtail.models import Page
from wagtail.query import PageQuerySet

from .languages import DEFAULT_LANGUAGE, lead, lead_version, shown_language

CLASH_MESSAGE = (
    "Another page already uses this address: “{title}” ({language}). Choose a different slug."
)
LANGUAGE_NAMES = {"en": "English", "hi": "Hindi"}


def site_root() -> Page | None:
    from cms.paths import site_root as root

    return root()


def _join(base: str, slug: str) -> str:
    return f"/{slug}" if base == "/" else f"{base}/{slug}"


def address(page: Page, root: Page | None = None) -> str | None:
    """`/about` for every version of the About page; None outside the site."""
    root = root or site_root()
    if root is None:
        return None
    if page.translation_key == root.translation_key:
        return "/"
    lead = lead_version(page)
    parent = lead.get_parent() if lead.pk else None
    if parent is None or parent.depth < root.depth:
        return None
    base = address(parent, root)
    return None if base is None else _join(base, lead.slug)


def _children_of(parents: list[Page]) -> Q:
    under = Q()
    for parent in parents:
        under |= Q(path__startswith=parent.path, depth=parent.depth + 1)
    return under


def resolve(path: str) -> Page | None:
    """The live lead page at a locale-free address (specific), or None."""
    root = site_root()
    if root is None:
        return None
    current = list(Page.objects.live().filter(translation_key=root.translation_key))
    if not current:
        return None
    chosen: Page | None = next((p for p in current if p.locale_id == root.locale_id), current[0])
    for segment in [part for part in path.split("/") if part]:
        # only the children named `segment`, never all children (a home holds thousands)
        under = Page.objects.live().filter(_children_of(current))
        named = list(under.filter(slug=segment).select_related("locale"))
        english = [c for c in named if c.locale.language_code == DEFAULT_LANGUAGE]
        if english:
            chosen = english[0]
        else:
            # a Hindi slug is not an address when the item's English version is here (by its slug)
            english_keys = set(
                under.filter(
                    translation_key__in=[c.translation_key for c in named],
                    locale__language_code=DEFAULT_LANGUAGE,
                ).values_list("translation_key", flat=True)
            )
            others = [c for c in named if c.translation_key not in english_keys]
            if not others:
                return None
            chosen = others[0]
        current = list(under.filter(translation_key=chosen.translation_key))
    return chosen.specific if chosen is not None else None


def _versions(page: Page) -> list[Page]:
    """Every version (any status) of the item `page` belongs to."""
    return list(Page.objects.filter(translation_key=page.translation_key))


def clash(slug: str, parent: Page | None, instance: Page | None) -> Page | None:
    """A *different* item already at the address `parent`'s address + `slug`, or None.

    Lessons are addressed under their course (the chapter is skipped), so a lesson's slug must be
    free across every chapter of every version of its course; other pages across the children of
    every version of their parent (both languages' sections, homes, blogs)."""
    if parent is None or not slug:
        return None
    from courses.models import ChapterPage, LessonPage

    parent = parent.specific
    if isinstance(parent, ChapterPage):
        course = parent.get_parent()
        containers = _versions(course)
        scope = Q()
        for container in containers:
            scope |= Q(path__startswith=container.path, depth=container.depth + 2)
        candidates = LessonPage.objects.filter(scope)
    else:
        candidates = Page.objects.filter(_children_of(_versions(parent)))
    candidates = candidates.filter(slug=slug)
    if instance is not None:
        candidates = candidates.exclude(translation_key=instance.translation_key)
        if instance.pk:
            candidates = candidates.exclude(pk=instance.pk)
    found = candidates.select_related("locale").order_by("depth", "path").first()
    return found.specific if found is not None else None


def clash_message(page: Any) -> str:
    language = LANGUAGE_NAMES.get(shown_language(page), shown_language(page))
    return CLASH_MESSAGE.format(title=page.title, language=language)


def homes() -> list[Page]:
    """The live home of every language (the site root and its translations)."""
    root = site_root()
    if root is None:
        return []
    return list(Page.objects.live().filter(translation_key=root.translation_key))


def public_pages(*types: type[Page]) -> PageQuerySet:
    """Live pages of `types` in any language tree, one per item (the lead), leaving out pages under
    an unpublished page of the same types in their own tree (017 FR-019, both languages)."""
    found = homes()
    if not found:
        return cast(PageQuerySet, Page.objects.none())
    under = Q()
    for home in found:
        under |= Q(path__startswith=home.path)
    pages = Page.objects.live().filter(under).type(*types)
    for path in Page.objects.filter(under, live=False).type(*types).values_list("path", flat=True):
        pages = pages.exclude(path__startswith=path)
    return cast(PageQuerySet, lead(pages))
