"""Public filtering and result rows (slice 010, research R7; contract `SearchResult`).

Candidates from the index pass the existing public rules here, so a stale index row never shows non-
public content. Rows carry what a result line needs, in the reader's language (English with
``fallback`` when the item has no live translation); never private data.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any
from uuid import UUID

from django.core.cache import cache
from wagtail.models import Page

from blog import public as blog_public
from cms.blocks.common import image_payload
from core.languages import shown_language
from courses.models import ChapterPage, CoursePage, LearningPath, LessonPage
from courses.paths import course_path, learning_path_path, lesson_path
from courses.public import (
    VISIBLE_LESSON,
    course_candidates,
    localized_pages,
    localized_snippets,
    public_courses,
    public_lessons_by_key,
    public_paths,
)
from qa.public import public_questions, question_path

from .models import Kind

THUMB_WIDTHS = (160, 320)


def public_subset(kind: str, keys: Iterable[UUID]) -> set[UUID]:
    """The keys among `keys` that are public now."""
    keys = list(keys)
    if not keys:
        return set()
    if kind == Kind.COURSE:
        qs = public_courses().filter(translation_key__in=keys)
    elif kind == Kind.LESSON:
        return _public_lesson_keys(keys)
    elif kind == Kind.QUESTION:
        qs = public_questions().filter(translation_key__in=keys)
    elif kind == Kind.ARTICLE:
        qs = blog_public.public_articles().filter(translation_key__in=keys)
    else:
        qs = public_paths().filter(translation_key__in=keys)
    return set(qs.values_list("translation_key", flat=True))


def _public_lesson_keys(keys: list[UUID]) -> set[UUID]:
    """The rule of `courses.public.public_lessons_by_key`, on keys and paths only (3 queries)."""
    lessons = list(
        LessonPage.objects.live()
        .filter(translation_key__in=keys)  # any language (slice 018d)
        .filter(VISIBLE_LESSON)
        .values_list("translation_key", "path")
    )
    chapter_paths = {path[: -Page.steplen] for _, path in lessons}
    live_chapters = set(
        ChapterPage.objects.live().filter(path__in=chapter_paths).values_list("path", flat=True)
    )
    course_paths = {path[: -Page.steplen] for path in live_chapters}
    live_courses = set(
        course_candidates().filter(path__in=course_paths).values_list("path", flat=True)
    )
    return {
        key
        for key, path in lessons
        if path[: -Page.steplen] in live_chapters and path[: -2 * Page.steplen] in live_courses
    }


def _row(kind: str, key: UUID, **fields: Any) -> dict[str, Any]:
    return {
        "kind": kind,
        "key": key,
        "lesson_count": None,
        "minutes": None,
        "thumbnail": None,
        "context": "",
        "content_locale": "en",
        **fields,
    }


def _courses(keys: list[UUID], language: str) -> dict[UUID, dict[str, Any]]:
    courses = list(
        public_courses().filter(translation_key__in=keys).select_related("subject", "cover")
    )
    served = localized_pages(courses, language)
    subjects = localized_snippets([c.subject for c in courses], language)
    out = {}
    for course in courses:
        page, fallback = served[course.translation_key]
        subject = subjects.get(course.subject.translation_key)
        out[course.translation_key] = _row(
            Kind.COURSE,
            course.translation_key,
            title=page.title,
            context=subject.name if subject else "",
            path=course_path(course),
            thumbnail=image_payload(course.cover, page.cover_alt, THUMB_WIDTHS),
            fallback=fallback,
            content_locale=shown_language(page),
            lesson_count=course.lesson_count,
            minutes=course.total_minutes,
        )
    return out


def _lessons(keys: list[UUID], language: str) -> dict[UUID, dict[str, Any]]:
    lessons = list(public_lessons_by_key(keys).values())
    served = localized_pages(lessons, language)
    # lesson → chapter → course: the course's tree path is two steps up
    course_paths = {lesson.path[: -2 * Page.steplen] for lesson in lessons}
    courses = {c.path: c for c in CoursePage.objects.filter(path__in=course_paths)}
    served_courses = localized_pages(list(courses.values()), language)
    out = {}
    for lesson in lessons:
        page, fallback = served[lesson.translation_key]
        course = courses.get(lesson.path[: -2 * Page.steplen])
        course_title = served_courses[course.translation_key][0].title if course else ""
        video = lesson.video
        out[lesson.translation_key] = _row(
            Kind.LESSON,
            lesson.translation_key,
            title=page.title,
            context=course_title,
            path=lesson_path(lesson, course),
            thumbnail=image_payload(video.poster, "", THUMB_WIDTHS) if video else None,
            fallback=fallback,
            content_locale=shown_language(page),
            minutes=page.duration_minutes,
        )
    return out


def _questions(keys: list[UUID], language: str) -> dict[UUID, dict[str, Any]]:
    questions = list(
        public_questions()
        .filter(translation_key__in=keys)
        .select_related("subject", "video", "video__poster")
    )
    served = localized_pages(questions, language)
    subjects = localized_snippets([q.subject for q in questions], language)
    out = {}
    for question in questions:
        page, fallback = served[question.translation_key]
        subject = subjects.get(question.subject.translation_key)
        video = question.video
        out[question.translation_key] = _row(
            Kind.QUESTION,
            question.translation_key,
            title=page.title,
            context=subject.name if subject else "",
            path=question_path(question),
            thumbnail=image_payload(video.poster, "", THUMB_WIDTHS) if video else None,
            fallback=fallback,
            content_locale=shown_language(page),
        )
    return out


def _articles(keys: list[UUID], language: str) -> dict[UUID, dict[str, Any]]:
    """The reader's language version when it is live, else the original (with `fallback`)."""
    pages = list(
        blog_public.listed(language)
        .filter(translation_key__in=keys)
        .select_related("category", "cover", "locale")
    )
    categories = blog_public.localized([p.category for p in pages], language)
    out = {}
    for page in pages:
        category = categories.get(page.category.translation_key) if page.category else None
        out[page.translation_key] = _row(
            Kind.ARTICLE,
            page.translation_key,
            title=page.title,
            context=category.name if category else "",
            path=f"/blog/{page.slug}",
            thumbnail=image_payload(page.cover, "", THUMB_WIDTHS),
            fallback=bool(getattr(page, "fallback", False)),
            content_locale=page.locale.language_code,
            minutes=page.reading_minutes,
        )
    return out


def _paths(keys: list[UUID], language: str) -> dict[UUID, dict[str, Any]]:
    paths = list(public_paths().filter(translation_key__in=keys).select_related("cover"))
    served = localized_snippets(paths, language)
    out = {}
    for path in paths:
        shown: LearningPath = served.get(path.translation_key, path)
        out[path.translation_key] = _row(
            Kind.PATH,
            path.translation_key,
            title=shown.title,
            context=" ".join(shown.description.split())[:120],
            path=learning_path_path(path),
            thumbnail=image_payload(path.cover, shown.cover_alt, THUMB_WIDTHS),
            fallback=shown_language(shown) != language,
            content_locale=shown_language(shown),
            lesson_count=path.items.count(),
        )
    return out


_HYDRATORS = {
    Kind.COURSE: _courses,
    Kind.LESSON: _lessons,
    Kind.QUESTION: _questions,
    Kind.PATH: _paths,
    Kind.ARTICLE: _articles,
}


ROW_SECONDS = 300
LANGUAGES = ("en", "hi")


def row_key(kind: str, key: UUID, language: str) -> str:
    return f"search:row:{kind}:{key}:{language}"


def forget_rows(kind: str, key: UUID) -> None:
    """Called by indexing when an item is re-indexed or removed (its text or visibility changed)."""
    cache.delete_many([row_key(kind, key, language) for language in LANGUAGES])


def rows(kind: str, keys: list[UUID], language: str) -> list[dict[str, Any]]:
    """Result rows for public keys, in the given order (keys no longer public are skipped).

    Rows are cached per item and language (titles, context and thumbnails rarely change, and every
    change re-indexes the item, which forgets its rows); callers pass keys that are public *now*.
    """
    if not keys:
        return []
    cached = cache.get_many([row_key(kind, key, language) for key in keys])
    found = {
        key: cached[row_key(kind, key, language)]
        for key in keys
        if row_key(kind, key, language) in cached
    }
    missing = [key for key in keys if key not in found]
    if missing:
        fresh = _HYDRATORS[Kind(kind)](missing, language)
        cache.set_many(
            {row_key(kind, key, language): row for key, row in fresh.items()}, ROW_SECONDS
        )
        found.update(fresh)
    return [found[key] for key in keys if key in found]
