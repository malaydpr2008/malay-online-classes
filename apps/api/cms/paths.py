"""Canonical public paths (research R4).

Every page is addressed by the path of its *English* page relative to the site root (the English
HomePage), without a trailing slash: `/`, `/about`, `/legal/privacy`. Hindi pages share the path of
their English source; the web adds the `/hi` prefix.
"""

from __future__ import annotations

from django.conf import settings
from wagtail.models import Locale, Page, Site

DEFAULT_LANGUAGE = settings.LANGUAGE_CODE
LANGUAGES = [code for code, _ in settings.LANGUAGES]

# Top-level slugs that would shadow a web app route or a router path (FR-013).
RESERVED_SLUGS = frozenset(
    {
        "accounts", "admin", "answers", "api", "auth", "blog", "cms-admin", "cms-preview",
        "cms-revalidate", "courses", "dev", "donate", "embed", "en", "feeds", "healthz", "hi",
        "institute", "masterclass", "me", "media", "paths", "portal", "robots.txt", "sitemap.xml",
        "staff", "static", "subjects", "uploads", "_next", "_allauth",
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
    """`/about` for any language version of the About page; None if it is outside the site."""
    root = root or site_root()
    source = source_page(page)
    if root is None or source is None or not source.url_path.startswith(root.url_path):
        return None
    rest = source.url_path[len(root.url_path) :].strip("/")
    return f"/{rest}" if rest else "/"


def normalise_path(path: str) -> str:
    rest = "/".join(part for part in path.split("/") if part)
    return f"/{rest}" if rest else "/"


def find_live_page(path: str) -> Page | None:
    """The live English page at a canonical path (specific instance)."""
    root = site_root()
    if root is None:
        return None
    rest = normalise_path(path).strip("/")
    url_path = root.url_path + (f"{rest}/" if rest else "")
    page = (
        Page.objects.live()
        .filter(url_path=url_path, locale__language_code=DEFAULT_LANGUAGE)
        .first()
    )
    if page is None:
        return None
    # a live page under an unpublished one is not public (017 FR-019: /institute/gallery)
    if Page.objects.ancestor_of(page).filter(depth__gt=root.depth, live=False).exists():
        return None
    return page.specific


def localized(page: Page, language: str) -> tuple[Page, bool]:
    """(page to serve, fallback?) — the live translation, or the English page with fallback=True."""
    if language == DEFAULT_LANGUAGE:
        return page, False
    translation = (
        Page.objects.live()
        .filter(translation_key=page.translation_key, locale__language_code=language)
        .first()
    )
    if translation is None:
        return page, True
    return translation.specific, False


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
