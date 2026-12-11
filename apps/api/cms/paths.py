"""Canonical public paths (research R4).

Every page is addressed by a locale-free path without a trailing slash: `/`, `/about`,
`/legal/privacy`. A page's path is its English page's path when it has a live English version, and
its own (under its parent's path) when it exists only in Hindi (slice 018d, `core.addresses`). Hindi
versions share the path; the web adds the `/hi` prefix.
"""

from __future__ import annotations

from django.conf import settings
from wagtail.models import Locale, Page, Site

DEFAULT_LANGUAGE = settings.LANGUAGE_CODE
LANGUAGES = [code for code, _ in settings.LANGUAGES]

# Top-level slugs that would shadow a web app route or a router path (FR-013).
RESERVED_SLUGS = frozenset(
    {
        "accounts", "admin", "answers", "api", "auth", "blog", "check", "cms-admin", "cms-preview",
        "cms-revalidate", "courses", "dev", "donate", "embed", "en", "feeds", "healthz", "hi",
        "institute", "institutes", "masterclass", "me", "media", "paths", "portal", "robots.txt",
        "setu", "sitemap.xml", "staff", "static", "subjects", "uploads", "vidya-setu", "_next",
        "_allauth",
    }
)  # fmt: skip


def site_root() -> Page | None:
    site = Site.objects.filter(is_default_site=True).select_related("root_page").first()
    return site.root_page if site else None


def default_locale() -> Locale:
    return Locale.objects.get(language_code=DEFAULT_LANGUAGE)


def source_page(page: Page) -> Page | None:
    """The default-language (English) page that defines `page`'s path."""
    if page.locale.language_code == DEFAULT_LANGUAGE:
        return page
    return Page.objects.filter(
        translation_key=page.translation_key, locale=default_locale()
    ).first()


def canonical_path(page: Page, root: Page | None = None) -> str | None:
    """`/about` for any language version of the About page; None if it is outside the site.

    Slice 018d: built from the item's lead versions (`core.addresses`), so a page written only in
    Hindi has an address too (its parent's address + its own slug)."""
    from core.addresses import address

    return address(page, root)


def normalise_path(path: str) -> str:
    rest = "/".join(part for part in path.split("/") if part)
    return f"/{rest}" if rest else "/"


def find_live_page(path: str) -> Page | None:
    """The live lead page at a canonical path (specific): English when it is live, otherwise the
    version that exists (slice 018d). A live page under an unpublished page of its own language is
    not public (017 FR-019: /institute/gallery)."""
    from core.addresses import resolve

    return resolve(normalise_path(path))


def localized(page: Page, language: str) -> tuple[Page, bool]:
    """(page to serve, fallback?): the live version in `language`, else `page` with fallback=True.
    Both ways (slice 018d): an English reader of a Hindi-only page gets it with fallback=True."""
    from core.languages import serve_one

    served, fallback = serve_one(page, language)
    return served.specific, fallback


def prefixed(path: str, language: str) -> str:
    """Locale-prefixed public URL path, as used in rich text (`/hi/about`, `/hi`)."""
    if language == DEFAULT_LANGUAGE:
        return path
    return f"/{language}" if path == "/" else f"/{language}{path}"


def section_page_id(model: type[Page], language: str) -> int | None:
    """The live section page (courses, Answers) in `language`, else English: its id for "Edit this
    page" (slice 018b). None while the section doesn't exist."""
    pages = model.objects.live().filter(locale__language_code__in={language, DEFAULT_LANGUAGE})
    ids = dict(pages.values_list("locale__language_code", "pk"))
    return ids.get(language) or ids.get(DEFAULT_LANGUAGE)
