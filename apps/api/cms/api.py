"""Payload builders for the CMS API (contracts/cms-api.md).

Call them inside `translation.override(language)`.
"""

from __future__ import annotations

from typing import Any

from django.utils import timezone
from wagtail.models import Page

from donations.upi import upi_payload
from institute.api import institute_payload

from .models import (
    Announcement,
    BasePage,
    Footer,
    HomePage,
    LegalPage,
    NavigationMenu,
    SiteSettings,
    StandardPage,
)
from .paths import DEFAULT_LANGUAGE, canonical_path

PAGE_TYPES: dict[type[BasePage], str] = {HomePage: "home", LegalPage: "legal"}


def _page_types() -> dict[type[BasePage], str]:
    from donations.models import DonatePage
    from institute.models import InstituteGalleryPage, InstitutePage

    return {
        **PAGE_TYPES,
        DonatePage: "donate",
        InstitutePage: "institute",
        InstituteGalleryPage: "institute_gallery",
    }


def page_type(page: BasePage) -> str:
    return _page_types().get(type(page), "standard")


def og_image(image: Any) -> dict[str, Any] | None:
    if image is None:
        return None
    try:
        rendition = image.get_rendition("fill-1200x630|format-jpeg")
    except Exception:
        return None
    return {
        "src": rendition.url,
        "width": rendition.width,
        "height": rendition.height,
        "alt": "",
        "sources": [],
    }


def social_image(page: BasePage, language: str) -> dict[str, Any] | None:
    """The uploaded social image, else the branded card (slice 008, research R3)."""
    from sharing import cards

    uploaded = og_image(page.social_image)
    if uploaded is not None:
        return uploaded
    if not page.pk:
        return None  # previews of unsaved pages
    return cards.seo_image(cards.page_card(page, language))


def translations_of(page: Page, path: str) -> list[dict[str, str]]:
    languages = (
        Page.objects.live()
        .filter(translation_key=page.translation_key)
        .values_list("locale__language_code", flat=True)
    )
    return [{"locale": code, "path": path} for code in sorted(set(languages))]


def page_payload(page: BasePage, *, language: str, fallback: bool, path: str) -> dict[str, Any]:
    body = page.body.stream_block.get_api_representation(page.body) if page.body else []
    kind = page_type(page)
    if kind == "institute_gallery":
        from institute.gallery import gallery_block

        body = [gallery_block(language), *body]  # every item (017 contracts/site-api.md)
    legal = None
    if isinstance(page, LegalPage):
        legal = {"version": page.version, "last_updated": page.last_updated}
    return {
        "id": page.pk or 0,
        "page_id": page.pk or 0,  # one name for "the page shown" in every payload (018b)
        "page_type": kind,
        "title": page.title,
        "path": path,
        "locale": language,
        "content_locale": page.locale.language_code,
        "fallback": fallback,
        "seo": {
            "title": page.seo_title or page.title,
            "description": page.search_description or "",
            "noindex": page.noindex,
            "image": social_image(page, language),
        },
        "translations": translations_of(page, path) if page.pk else [],
        "legal": legal,
        "last_published_at": page.last_published_at,
        "body": body,
        # the floating WhatsApp button and structured data of the institute pages (017 R11, R12)
        "institute": (
            institute_payload(language) if kind in ("institute", "institute_gallery") else None
        ),
    }


def _in_language(queryset: Any, language: str) -> Any:
    """Objects in `language`, falling back to the default language when there are none."""
    localized = queryset.filter(locale__language_code=language)
    if language != DEFAULT_LANGUAGE and not localized.exists():
        return queryset.filter(locale__language_code=DEFAULT_LANGUAGE)
    return localized


def stream_links(stream: Any) -> list[dict[str, Any]]:
    links = (child.block.get_api_representation(child.value) for child in stream)
    return [link for link in links if link]


def footer_payload(footer: Footer | None) -> dict[str, Any] | None:
    if footer is None:
        return None
    columns = []
    for child in footer.columns:
        link_block = child.block.child_blocks["links"].child_block
        column_links = (link_block.get_api_representation(link) for link in child.value["links"])
        columns.append(
            {"title": child.value["title"], "links": [link for link in column_links if link]}
        )
    return {"about": footer.about, "columns": columns, "copyright": footer.copyright}


def active_announcement(language: str) -> dict[str, Any] | None:
    now = timezone.now()
    active = Announcement.objects.filter(starts_at__lte=now, ends_at__gt=now).order_by("-starts_at")
    announcement = _in_language(active, language).first()
    if announcement is None:
        return None
    return {
        "id": announcement.dismiss_key,
        "message": announcement.message,
        "link": announcement.link(),
        "level": announcement.level,
        "dismissible": announcement.dismissible,
        "ends_at": announcement.ends_at,
    }


def site_payload(language: str) -> dict[str, Any]:
    settings = SiteSettings.load()
    menu = _in_language(
        NavigationMenu.objects.filter(key=NavigationMenu.Key.HEADER), language
    ).first()
    footer = _in_language(Footer.objects.all(), language).first()
    return {
        "settings": {
            "contact_email": settings.contact_email,
            "phone": settings.phone,
            "whatsapp": settings.whatsapp,
            "address": settings.address,
            "social": {
                "facebook": settings.facebook_url,
                "youtube": settings.youtube_url,
                "instagram": settings.instagram_url,
            },
            "upi_vpa": settings.upi_vpa,
            "upi": upi_payload(settings),
        },
        "navigation": stream_links(menu.items) if menu else [],
        "footer": footer_payload(footer),
        "announcement": active_announcement(language),
        "cards": site_cards(language),
        "institute": institute_payload(language),
        "sections": site_sections(),
    }


def site_sections() -> dict[str, bool]:
    """Which sections have something public, so the menus leave out empty doors (slice 026b FR-005).
    Each answer comes from the section's own public rule; either language counts (018d)."""
    from blog.public import public_articles
    from courses.public import public_courses, public_paths
    from qa.public import public_questions

    return {
        "courses": public_courses().exists(),
        "paths": public_paths().exists(),
        "answers": public_questions().exists(),
        "blog": public_articles().exists(),
    }


def site_cards(language: str) -> dict[str, dict[str, Any]]:
    """Preview images of home and the listing routes (slice 008, kind `site`)."""
    from sharing import cards

    return {name: cards.seo_image(cards.site_card(name, language)) for name in cards.SITE_CARDS}


def paths_payload() -> list[dict[str, Any]]:
    from institute.models import InstitutePage

    from .paths import site_root

    root = site_root()
    if root is None:
        return []
    from core.addresses import public_pages

    # every language tree, one row per page (slice 018d: a page written only in Hindi is listed)
    pages = public_pages(HomePage, StandardPage, LegalPage, InstitutePage).specific()
    languages: dict[Any, set[str]] = {}
    for key, code in Page.objects.live().values_list("translation_key", "locale__language_code"):
        languages.setdefault(key, set()).add(code)
    result = []
    for page in pages:
        path = canonical_path(page, root)
        if path is not None:
            result.append(
                {
                    "path": path,
                    "page_type": page_type(page),
                    "locales": sorted(
                        languages.get(page.translation_key, {page.locale.language_code})
                    ),
                    "last_published_at": page.last_published_at,
                }
            )
    return result
