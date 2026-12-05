"""Sitemap entries (slice 008, research R8, FR-018/FR-019).

The web renders the XML; the visibility rules stay here and reuse the public selectors, so drafts,
non-public courses, hidden YouTube lessons, noindex pages and Hindi fallbacks never appear.
An entry is `{path, lastmod, locales}`: `path` is locale-less, `locales` lists `hi` only for a
live Hindi version.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from datetime import datetime
from functools import partial
from math import ceil
from typing import Any

from wagtail.models import Page

from courses.models import Format, LearningPath, Subject
from courses.paths import course_path, learning_path_path, lesson_path, subject_path
from courses.public import public_courses, public_lessons, public_paths, public_subjects
from qa.public import public_questions, question_path

SITEMAP_PAGE_SIZE = 40_000  # search engines accept 50,000 URLs per file
LISTING_ROUTES = ("/courses", "/paths", "/answers")

Entry = dict[str, Any]


def _languages(
    model: type[Any], keys: Iterable[Any], live_field: bool = True
) -> dict[Any, set[str]]:
    rows = model.objects.filter(translation_key__in=list(keys))
    if live_field:
        rows = rows.filter(live=True)
    languages: dict[Any, set[str]] = {}
    for key, code in rows.values_list("translation_key", "locale__language_code"):
        languages.setdefault(key, set()).add(code)
    return languages


def _page_dates(keys: Iterable[Any]) -> dict[Any, tuple[set[str], datetime | None]]:
    """translation_key → (live languages, latest publication) over every live language version."""
    result: dict[Any, tuple[set[str], datetime | None]] = {}
    rows = Page.objects.live().filter(translation_key__in=list(keys))
    for key, code, published in rows.values_list(
        "translation_key", "locale__language_code", "last_published_at"
    ):
        languages, latest = result.get(key, (set(), None))
        languages.add(code)
        if published and (latest is None or published > latest):
            latest = published
        result[key] = (languages, latest)
    return result


def _entry(path: str, lastmod: datetime | None, languages: Iterable[str]) -> Entry:
    return {"path": path, "lastmod": lastmod, "locales": sorted(set(languages) | {"en"})}


def _from_pages(pages: list[Any], path_of: Callable[[Any], str]) -> list[Entry]:
    info = _page_dates(page.translation_key for page in pages)
    entries = []
    for page in pages:
        languages, lastmod = info.get(page.translation_key, ({"en"}, page.last_published_at))
        entries.append(_entry(path_of(page), lastmod, languages))
    return entries


def pages_section() -> list[Entry]:
    from cms.models import HomePage, LegalPage, StandardPage
    from cms.paths import canonical_path, site_root
    from donations.models import DonatePage
    from institute.models import InstituteGalleryPage, InstitutePage

    root = site_root()
    entries: list[Entry] = []
    if root is not None:
        # a live page under an unpublished one is not public (017 FR-019, cms.paths.find_live_page)
        hidden = tuple(
            Page.objects.descendant_of(root).filter(live=False).values_list("path", flat=True)
        )
        pages = [
            page
            for page in Page.objects.live()
            .public()
            .descendant_of(root, inclusive=True)
            .filter(locale__language_code="en")
            .type(
                HomePage, StandardPage, LegalPage, DonatePage, InstitutePage, InstituteGalleryPage
            )
            .specific()
            if not page.noindex and not (hidden and page.path.startswith(hidden))
        ]
        info = _page_dates(page.translation_key for page in pages)
        for page in pages:
            path = canonical_path(page, root)
            if path is None:
                continue
            languages, lastmod = info.get(page.translation_key, ({"en"}, page.last_published_at))
            entries.append(_entry(path, lastmod, languages))
    entries += [_entry(path, None, ("en", "hi")) for path in LISTING_ROUTES]
    return entries


def courses_section() -> list[Entry]:
    return _from_pages(list(public_courses()), course_path)


def _lesson_path(lesson: Any, course: Any) -> str:
    return lesson_path(lesson, course)


def lessons_section() -> list[Entry]:
    entries: list[Entry] = []
    for course in public_courses().exclude(format=Format.MASTERCLASS):
        entries += _from_pages(public_lessons(course), partial(_lesson_path, course=course))
    return entries


def questions_section() -> list[Entry]:
    return _from_pages(list(public_questions()), question_path)


def paths_section() -> list[Entry]:
    paths = list(public_paths())
    languages = _languages(LearningPath, (p.translation_key for p in paths))
    return [
        _entry(learning_path_path(p), p.last_published_at, languages.get(p.translation_key, ()))
        for p in paths
    ]


def subjects_section() -> list[Entry]:
    subjects = list(public_subjects())
    languages = _languages(Subject, (s.translation_key for s in subjects), live_field=False)
    return [_entry(subject_path(s), None, languages.get(s.translation_key, ())) for s in subjects]


def blog_section() -> list[Entry]:
    """Slice 018 (ADR-0016): every public article with exactly its live languages (a Hindi-only
    article is listed at `/hi/blog/…` only), then `/blog` and the category, tag and author lists
    that hold public articles, in each language whose blog is live. Empty while no blog is live."""
    from blog import public as blog_public
    from blog.models import ArticleAuthor, ArticleTag, BlogIndexPage

    live = sorted(set(BlogIndexPage.objects.live().values_list("locale__language_code", flat=True)))
    if not live:
        return []
    articles = blog_public.public_articles().filter(noindex=False)
    found: dict[Any, tuple[str, set[str], datetime | None]] = {}
    for key, slug, code, published in articles.order_by("pk").values_list(
        "translation_key", "slug", "locale__language_code", "last_published_at"
    ):
        first_slug, languages, latest = found.get(key, (slug, set(), None))
        languages.add(code)
        if published and (latest is None or published > latest):
            latest = published
        found[key] = (first_slug, languages, latest)
    if not found:
        return [_blog_entry("/blog", None, live)]
    newest = max((latest for _, _, latest in found.values() if latest), default=None)
    entries = [_blog_entry("/blog", newest, live)]
    keys = list(found)
    lists = (
        ("category", articles.exclude(category=None).values_list("category__slug", flat=True)),
        (
            "tag",
            ArticleTag.objects.filter(page__translation_key__in=keys).values_list(
                "tag__slug", flat=True
            ),
        ),
        (
            "author",
            ArticleAuthor.objects.filter(page__translation_key__in=keys).values_list(
                "author__slug", flat=True
            ),
        ),
    )
    for kind, slugs in lists:
        entries += [_blog_entry(f"/blog/{kind}/{s}", None, live) for s in sorted(set(slugs))]
    entries += [
        _blog_entry(f"/blog/{slug}", latest, languages)
        for slug, languages, latest in found.values()
    ]
    return entries


def _blog_entry(path: str, lastmod: datetime | None, languages: Iterable[str]) -> Entry:
    return {"path": path, "lastmod": lastmod, "locales": sorted(set(languages))}


SECTIONS: dict[str, Callable[[], list[Entry]]] = {
    "pages": pages_section,
    "courses": courses_section,
    "lessons": lessons_section,
    "paths": paths_section,
    "subjects": subjects_section,
    "questions": questions_section,
    "blog": blog_section,
}


def page_count(entries: list[Entry]) -> int:
    return ceil(len(entries) / SITEMAP_PAGE_SIZE)


def page_of(entries: list[Entry], page: int) -> list[Entry] | None:
    """Entries of a 1-based page, or None past the end."""
    if page < 1 or page > max(page_count(entries), 1):
        return None
    start = (page - 1) * SITEMAP_PAGE_SIZE
    return entries[start : start + SITEMAP_PAGE_SIZE]


def sections() -> list[dict[str, Any]]:
    """Every non-empty section with its latest change and its number of pages."""
    result = []
    for name, build in SECTIONS.items():
        entries = build()
        if not entries:
            continue
        dates = [entry["lastmod"] for entry in entries if entry["lastmod"]]
        result.append(
            {"name": name, "lastmod": max(dates) if dates else None, "pages": page_count(entries)}
        )
    return result
