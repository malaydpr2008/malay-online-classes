"""Payloads of the blog API (specs/018-blog/contracts/api.md). Reads only through `blog.public`.

Public shapes are allow-lists: an author's linked account, email or instructor never leave here
(FR-029).
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any
from uuid import UUID

from django.db.models import Count, QuerySet
from rest_framework.exceptions import NotFound

from cms.api import og_image
from cms.blocks.common import image_payload
from courses.api import stream_api
from courses.models import Tag
from courses.toc import add_heading_ids
from sharing import cards as share_cards

from . import public
from .models import ArticlePage, ArticleTag, Author, BlogCategory, BlogIndexPage
from .paths import BLOG, list_path

COVER_WIDTHS = (480, 800, 1200, 1600)
PHOTO_WIDTHS = (96, 192)
UPDATED_AFTER = timedelta(days=1)
CATEGORY_CHIPS = 12
POPULAR_TAGS = 10
FILTERS = ("category", "tag", "author")
FEED_SIZE = 50


def article_path(page: ArticlePage) -> str:
    """Locale-free path; the web adds the language of the version it links to."""
    return f"{BLOG}/{page.slug}"


def _like_counts(pages: list[ArticlePage]) -> dict[UUID, int | None]:
    from engagement.likes import public_counts  # engagement builds on blog targets

    originals = public.originals([page.translation_key for page in pages])
    counts = public_counts(ArticlePage, list(originals.values()), anchored=False)
    return {key: counts.get(page.pk) for key, page in originals.items()}


def author_ref(author: Author) -> dict[str, Any]:
    return {
        "slug": author.slug,
        "name": author.name,
        "photo": image_payload(author.photo, author.name, PHOTO_WIDTHS),
    }


def author_public(author: Author) -> dict[str, Any]:
    return {**author_ref(author), "bio": author.bio}


def _authors_of(pages: list[ArticlePage], language: str) -> dict[int, list[Author]]:
    links = {page.pk: [link.author for link in page.article_authors.all()] for page in pages}
    localized = public.localized([a for authors in links.values() for a in authors], language)
    return {pk: [localized[a.translation_key] for a in authors] for pk, authors in links.items()}


def cards(pages: list[ArticlePage], language: str) -> list[dict[str, Any]]:
    """Cards in the given order. `pages` carry `fallback`/`shown_language` from `public.listed`."""
    if not pages:
        return []
    categories = public.localized([page.category for page in pages], language)
    authors = _authors_of(pages, language)
    likes = _like_counts(pages)
    result = []
    for page in pages:
        category = categories.get(page.category.translation_key) if page.category else None
        shown = getattr(page, "shown_language", page.locale.language_code)
        result.append(
            {
                "key": page.translation_key,
                "slug": page.slug,
                "path": article_path(page),
                "title": page.title,
                "dek": page.dek,
                "cover": image_payload(page.cover, page.cover_alt, COVER_WIDTHS),
                "category": {"slug": category.slug, "name": category.name} if category else None,
                "authors": [author_ref(a) for a in authors.get(page.pk, [])],
                "published_at": page.published_at or page.first_published_at,
                "reading_minutes": page.reading_minutes,
                "shown_language": shown,
                "fallback": bool(getattr(page, "fallback", shown != language)),
                "like_count": likes.get(page.translation_key),
            }
        )
    return result


# ── Blog home ──────────────────────────────────────────────────────────────────────────────


def _category_chips(listed: QuerySet[ArticlePage], language: str) -> list[dict[str, Any]]:
    counts = {
        row["category__translation_key"]: row["n"]
        for row in listed.order_by().values("category__translation_key").annotate(n=Count("pk"))
        if row["category__translation_key"]
    }
    found = BlogCategory.objects.filter(translation_key__in=list(counts)).order_by(
        "sort_order", "name"
    )
    localized = public.localized(list({c.translation_key: c for c in found}.values()), language)
    chips = sorted(localized.values(), key=lambda c: (c.sort_order, c.name))
    return [
        {"slug": c.slug, "name": c.name, "count": counts[c.translation_key]}
        for c in chips[:CATEGORY_CHIPS]
    ]


def _popular_tags(listed: QuerySet[ArticlePage], language: str) -> list[dict[str, Any]]:
    rows = list(
        ArticleTag.objects.filter(page__in=listed.order_by().values("pk"))
        .values("tag__translation_key")
        .annotate(n=Count("id"))
        .order_by("-n", "tag__translation_key")[:POPULAR_TAGS]
    )
    keys = [row["tag__translation_key"] for row in rows]
    one_each = {tag.translation_key: tag for tag in Tag.objects.filter(translation_key__in=keys)}
    tags = public.localized(list(one_each.values()), language)
    result = []
    for row in rows:
        tag = tags.get(row["tag__translation_key"])
        if tag is not None:
            result.append({"slug": tag.slug, "name": tag.name, "count": row["n"]})
    return result


def _translations(language_codes: list[str], path: str) -> list[dict[str, str]]:
    return [{"locale": code, "path": path} for code in sorted(set(language_codes))]


def blog_payload(language: str) -> dict[str, Any]:
    index = public.blog(language)
    if index is None:
        raise NotFound("The blog isn't published in this language.")
    listed = public.listed(language)
    first = (
        listed.filter(featured=True).values_list("pk", flat=True)[:1]
        or (listed.values_list("pk", flat=True)[:1])
    )
    featured = next(iter(public.cards_for(list(first), language)), None)
    live = BlogIndexPage.objects.live().values_list("locale__language_code", flat=True)
    return {
        "page_id": index.pk,  # its editor (018b)
        "title": index.title,
        "intro": stream_api(index.body),
        "featured": cards([featured], language)[0] if featured else None,
        "categories": _category_chips(listed, language),
        "tags": _popular_tags(listed, language),
        "seo": {
            "title": index.seo_title or index.title,
            "description": index.search_description,
            "noindex": index.noindex,
            "image": og_image(index.social_image)
            or _card_image(share_cards.blog_card("home", language)),
        },
        "translations": _translations(list(live), BLOG),
        "feed_url": list_path(language=language) + "/feed.xml",
    }


def _card_image(card: share_cards.Card | None) -> dict[str, Any] | None:
    return share_cards.seo_image(card) if card else None


# ── Lists ──────────────────────────────────────────────────────────────────────────────────


def _filter_object(kind: str, slug: str, language: str) -> dict[str, Any]:
    model: Any = {"category": BlogCategory, "tag": Tag, "author": Author}[kind]
    found = list(model.objects.filter(slug=slug))
    if not found:
        raise NotFound(f"No {kind} “{slug}”.")
    item = public.localized(found[:1], language)[found[0].translation_key]
    data: dict[str, Any] = {"kind": kind, "slug": item.slug, "name": item.name}
    if kind == "category":
        data["description"] = item.description
    if kind == "author":
        data["author"] = author_public(item)
    data["seo"] = {
        "title": item.name,
        "description": getattr(item, "description", "") or getattr(item, "bio", ""),
        "noindex": False,
        "image": _card_image(share_cards.blog_card(f"{kind}-{item.slug}", language)),
    }
    return data


def articles_payload(
    language: str, page: int = 1, filters: dict[str, str] | None = None
) -> dict[str, Any]:
    if not public.blog_live(language):
        raise NotFound("The blog isn't published in this language.")
    listed = public.listed(language)
    applied = {k: v for k, v in (filters or {}).items() if k in FILTERS and v}
    if len(applied) > 1:
        raise NotFound("Use one filter at a time.")
    filter_data = None
    for kind, slug in applied.items():
        filter_data = _filter_object(kind, slug, language)
        listed = {"category": public.by_category, "tag": public.by_tag, "author": public.by_author}[
            kind
        ](listed, slug)
    keys = public.keys_of(listed)  # one narrow query gives the total and the page (SC-002)
    total = len(keys)
    pages = public.page_count(total)
    if page < 1 or (page > pages and page > 1):
        raise NotFound("No such page.")
    start = (page - 1) * public.PAGE_SIZE
    results = public.cards_for(keys[start : start + public.PAGE_SIZE], language)
    return {
        "count": total,
        "page": page,
        "pages": pages,
        "results": cards(results, language),
        "filter": filter_data,
    }


# ── Article ────────────────────────────────────────────────────────────────────────────────


def article_payload(slug: str, language: str) -> dict[str, Any]:
    found = public.article_for(slug, language)
    if found is None:
        raise NotFound("No article at this address.")
    page, fallback = found
    page = (
        ArticlePage.objects.select_related("cover", "category", "locale")
        .prefetch_related("article_authors__author__photo", "article_tags__tag")
        .get(pk=page.pk)
    )
    return article_detail(page, fallback, language)


def article_detail(page: ArticlePage, fallback: bool, language: str) -> dict[str, Any]:
    """The article page's payload from a version already chosen (public route) or a draft (the
    admin preview, slice 018d US3)."""
    shown = page.locale.language_code
    page.shown_language, page.fallback = shown, fallback
    card = cards([page], language)[0]
    body = stream_api(page.body)
    toc = add_heading_ids(body)
    authors = _authors_of([page], language)[page.pk]
    tags = public.localized([link.tag for link in page.article_tags.all()], language)
    versions = public.versions(page.translation_key)
    original = versions[0] if versions else page
    published = page.published_at or page.first_published_at
    updated = page.last_published_at
    show_updated = bool(published and updated and updated - published > UPDATED_AFTER)
    return {
        **card,
        "page_id": page.pk,  # the version shown: its editor (018b)
        "body": body,
        "toc": toc,
        "updated_at": updated if show_updated else None,
        "tags": [{"slug": t.slug, "name": t.name} for t in tags.values()],
        "authors": [author_public(a) for a in authors],
        "allow_comments": page.allow_comments,
        "original_language": original.locale.language_code,
        "translations": _translations(
            [v.locale.language_code for v in versions], article_path(page)
        ),
        "related": cards(public.related(page, language), language),
        "seo": {
            "title": page.seo_title or page.title,
            "description": page.search_description or page.dek,
            "noindex": page.noindex,
            "image": og_image(page.social_image)
            or share_cards.seo_image(share_cards.article_card(page, language)),
        },
    }


# ── Feed ───────────────────────────────────────────────────────────────────────────────────


def feed_payload(language: str) -> dict[str, Any]:
    """The latest articles of `language`'s blog, as its pages list them: the reader's version, or
    the other language's where theirs is missing, so no article drops out for language (owner,
    2026-12-08). A draft blog has an empty feed (contracts/api.md)."""
    from .content import TITLES

    index = public.blog(language)
    link = list_path(language=language)
    data: dict[str, Any] = {
        "title": index.title if index else TITLES.get(language, "Blog"),
        "link": link,
        "description": (index.search_description if index else "") or "",
        "items": [],
    }
    if index is None:
        return data
    pages = list(
        public.listed(language)
        .select_related("category", "locale")
        .prefetch_related("article_authors__author")[:FEED_SIZE]
    )
    categories = public.localized([p.category for p in pages], language)
    authors = _authors_of(pages, language)
    for page in pages:
        category = categories.get(page.category.translation_key) if page.category else None
        data["items"].append(
            {
                "title": page.title,
                "link": f"{link}/{page.slug}",
                "dek": page.dek,
                "published_at": page.published_at or page.first_published_at,
                "authors": [a.name for a in authors.get(page.pk, [])],
                "category": category.name if category else "",
            }
        )
    return data
