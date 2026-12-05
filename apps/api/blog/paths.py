"""Blog URLs and the slug rule (research R2): a slug names one article across both blogs."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from cms.paths import DEFAULT_LANGUAGE

BLOG = "/blog"
# slugs that would shadow a list route under /blog
RESERVED_ARTICLE_SLUGS = frozenset({"page", "category", "tag", "author", "feed", "feed.xml"})
LIST_KINDS = ("category", "tag", "author")


def prefixed(path: str, language: str) -> str:
    return path if language == DEFAULT_LANGUAGE else f"/{language}{path}"


def article_path(page: Any, language: str | None = None) -> str:
    """`/blog/{slug}` in the page's own language (or `language`)."""
    language = language or page.locale.language_code
    return prefixed(f"{BLOG}/{page.slug}", language)


def list_path(kind: str | None = None, slug: str = "", page: int = 1, language: str = "en") -> str:
    path = BLOG if kind is None else f"{BLOG}/{kind}/{slug}"
    if page > 1:
        path = f"{path}/page/{page}"
    return prefixed(path, language)


def slug_taken(slug: str, translation_key: UUID | None, exclude_pk: int | None = None) -> bool:
    """True when another article (another `translation_key`) already uses `slug` in either blog."""
    from .models import ArticlePage

    others = ArticlePage.objects.filter(slug=slug)
    if translation_key is not None:
        others = others.exclude(translation_key=translation_key)
    if exclude_pk is not None:
        others = others.exclude(pk=exclude_pk)
    return others.exists()
