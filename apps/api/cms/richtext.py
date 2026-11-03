"""Rich text for the API (research R14): locale-aware internal links + nh3 sanitising (FR-007)."""

from __future__ import annotations

import re
from html import unescape
from typing import Any

import nh3
from django.utils import translation
from wagtail.rich_text import LinkHandler, expand_db_html

from .paths import DEFAULT_LANGUAGE, canonical_path, prefixed

ALLOWED_TAGS = {
    "h2", "h3", "h4", "p", "br", "ul", "ol", "li", "a", "strong", "b", "em", "i",
    "blockquote", "hr",
}  # fmt: skip
ALLOWED_ATTRIBUTES = {"a": {"href"}}
URL_SCHEMES = {"http", "https", "mailto", "tel"}
_PAGE_HREF = re.compile(r'href="cms-page:(\d+)"')


class CmsPageLinkHandler(LinkHandler):
    """Replaces Wagtail's page link handler: a placeholder resolved per request locale below."""

    identifier = "page"

    @classmethod
    def expand_db_attributes(cls, attrs: dict[str, Any]) -> str:
        return f'<a href="cms-page:{int(attrs.get("id", 0))}">'


def _resolve_page_links(html: str, language: str) -> str:
    from wagtail.models import Page

    ids = {int(match) for match in _PAGE_HREF.findall(html)}
    if not ids:
        return html
    paths = {page.pk: canonical_path(page) for page in Page.objects.filter(pk__in=ids)}

    def replace(match: re.Match[str]) -> str:
        path = paths.get(int(match.group(1)))
        return f'href="{prefixed(path, language)}"' if path else 'href="#"'

    return _PAGE_HREF.sub(replace, html)


def render_rich_text(source: str, language: str | None = None) -> str:
    """DB rich text → safe HTML for the current (or given) language."""
    language = language or translation.get_language() or DEFAULT_LANGUAGE
    html = _resolve_page_links(expand_db_html(source or ""), language)
    return nh3.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        url_schemes=URL_SCHEMES,
        link_rel="noopener noreferrer",
    ).strip()


def plain_text(html: str) -> str:
    """Text only (FAQ JSON-LD answers)."""
    return " ".join(unescape(nh3.clean(html, tags=set())).split())
