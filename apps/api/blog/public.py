"""The public rules of the blog (research R2, R13; ADR-0016). Every public read goes through here.

- An article is public when it is live and its own language's blog is live.
- A language's lists exist only while that language's blog is live.
- Lists hold one row per article (`translation_key`): the version in the reader's language when it
  is public, otherwise the other version (`fallback`). Filtering and paging stay in the database.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from django.db.models import (
    Case,
    Count,
    Exists,
    F,
    OuterRef,
    Prefetch,
    Q,
    QuerySet,
    Subquery,
    Value,
    When,
)
from django.db.models.functions import Coalesce

from .models import ArticleAuthor, ArticlePage, ArticleTag, BlogIndexPage

PAGE_SIZE = 12
ORDER = (F("published_at").desc(nulls_last=True), "-pk")


def blog(language: str) -> BlogIndexPage | None:
    """The live blog of `language`, or None (a draft blog makes everything there "not found")."""
    return BlogIndexPage.objects.live().filter(locale__language_code=language).first()


def blog_live(language: str) -> bool:
    return blog(language) is not None


def public_articles() -> QuerySet[ArticlePage]:
    """Live articles under a live blog of their own language."""
    paths = list(BlogIndexPage.objects.live().values_list("path", flat=True))
    if not paths:
        return ArticlePage.objects.none()
    under = Q()
    for path in paths:
        under |= Q(path__startswith=path, depth=len(path) // ArticlePage.steplen + 1)
    return ArticlePage.objects.live().filter(under)


def listed(language: str) -> QuerySet[ArticlePage]:
    """One row per public article for `language`'s lists, newest first, with `shown_language` and
    `fallback` annotations. Empty while `language`'s blog is not live."""
    if not blog_live(language):
        return ArticlePage.objects.none()
    public = public_articles()
    own_version = public.filter(
        translation_key=OuterRef("translation_key"), locale__language_code=language
    )
    return _shown(
        public.filter(Q(locale__language_code=language) | ~Exists(own_version)), language
    ).order_by(*ORDER)


def _shown(queryset: QuerySet[ArticlePage], language: str) -> QuerySet[ArticlePage]:
    return queryset.annotate(
        shown_language=F("locale__language_code"),
        fallback=Case(
            When(locale__language_code=language, then=Value(False)),
            default=Value(True),
        ),
    )


def keys_of(queryset: QuerySet[ArticlePage]) -> list[int]:
    """The ordered primary keys of a list: a narrow query, cheap at volume (SC-002)."""
    return list(queryset.values_list("pk", flat=True))


def cards_for(pks: list[int], language: str) -> list[ArticlePage]:
    """Card rows for `pks`, in that order. Fetching the chosen rows by key keeps the wide row (body
    included) out of the sort over the whole list (5,000 articles: 49 ms → a few ms)."""
    if not pks:
        return []
    rows = with_card_data(_shown(ArticlePage.objects.filter(pk__in=pks), language))
    found = {row.pk: row for row in rows}
    return [found[pk] for pk in pks if pk in found]


def with_card_data(queryset: QuerySet[ArticlePage]) -> QuerySet[ArticlePage]:
    """Everything a card needs in a fixed number of queries (images with their renditions)."""
    from wagtail.images import get_image_model

    images = get_image_model().objects.prefetch_renditions()
    return queryset.select_related("category", "locale").prefetch_related(
        Prefetch("cover", queryset=images),
        Prefetch("article_authors__author__photo", queryset=images),
    )


def by_category(queryset: QuerySet[ArticlePage], slug: str) -> QuerySet[ArticlePage]:
    return queryset.filter(category__slug=slug)


def by_tag(queryset: QuerySet[ArticlePage], slug: str) -> QuerySet[ArticlePage]:
    return queryset.filter(Exists(ArticleTag.objects.filter(page=OuterRef("pk"), tag__slug=slug)))


def by_author(queryset: QuerySet[ArticlePage], slug: str) -> QuerySet[ArticlePage]:
    return queryset.filter(
        Exists(ArticleAuthor.objects.filter(page=OuterRef("pk"), author__slug=slug))
    )


def article_for(slug: str, language: str) -> tuple[ArticlePage, bool] | None:
    """(the version to serve at `language`'s address, fallback?) or None (not public there)."""
    if not blog_live(language):
        return None
    versions = list(public_articles().filter(slug=slug).select_related("locale"))
    if not versions:
        return None
    for page in versions:
        if page.locale.language_code == language:
            return page, False
    return versions[0], True


def versions(key: UUID) -> list[ArticlePage]:
    """Every public version of an article, original first."""
    return list(
        public_articles().filter(translation_key=key).select_related("locale").order_by("pk")
    )


def original(key: UUID) -> ArticlePage | None:
    """The first-created public version: the article's engagement target (ADR-0016)."""
    found = versions(key)
    return found[0] if found else None


def originals(keys: list[UUID]) -> dict[UUID, ArticlePage]:
    """translation_key → original public version, in one query."""
    result: dict[UUID, ArticlePage] = {}
    for page in public_articles().filter(translation_key__in=keys).order_by("pk"):
        result.setdefault(page.translation_key, page)
    return result


def localized(objects: list[Any], language: str) -> dict[Any, Any]:
    """translation_key → the snippet in `language`, else the object given (either direction)."""
    result = {obj.translation_key: obj for obj in objects if obj is not None}
    if not result:
        return result
    model = type(next(iter(result.values())))
    for obj in model.objects.filter(
        translation_key__in=list(result), locale__language_code=language
    ):
        result[obj.translation_key] = obj
    return result


def page_count(total: int) -> int:
    return max(1, -(-total // PAGE_SIZE))


RELATED = 3


def related(page: ArticlePage, language: str, limit: int = RELATED) -> list[ArticlePage]:
    """Up to `limit` other public articles for `language`'s reader (FR-012): same category and
    shared tags first (more shared tags first, then newest), then the closest in meaning. Rows
    carry `shown_language`/`fallback` like every list; never the article itself."""
    from search.related import fill

    rows = listed(language).exclude(translation_key=page.translation_key)
    tag_keys = list(
        ArticleTag.objects.filter(page__translation_key=page.translation_key)
        .values_list("tag__translation_key", flat=True)
        .distinct()
    )
    category_key = page.category.translation_key if page.category else None
    shared = (
        ArticleTag.objects.filter(
            page__translation_key=OuterRef("translation_key"), tag__translation_key__in=tag_keys
        )
        .order_by()  # Orderable's default ordering would split the count
        .values("page__translation_key")
    )
    scored = (
        rows.annotate(
            shared_tags=Coalesce(
                Subquery(
                    shared.annotate(n=Count("tag__translation_key", distinct=True)).values("n")[:1]
                ),
                0,
            ),
            same_category=Case(
                When(category__translation_key=category_key, then=Value(1)), default=Value(0)
            ),
        )
        .filter(Q(shared_tags__gt=0) | Q(same_category=1))
        .order_by(
            F("same_category").desc(),
            F("shared_tags").desc(),
            F("published_at").desc(nulls_last=True),
            "-pk",
        )
    )
    first = list(scored.values_list("translation_key", flat=True)[:limit])
    keys = fill(first, "article", page.translation_key, limit)
    chosen = with_card_data(rows.filter(translation_key__in=keys))
    found = {row.translation_key: row for row in chosen}
    return [found[key] for key in keys if key in found]
