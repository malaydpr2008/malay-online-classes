"""What Visitors may see (FR-010, FR-017, research R4). The API reads course content only here.

Public course = a live CoursePage under a live courses section of its own language, with at least
one public lesson (a live lesson in a live chapter). One row per course (`core.languages.lead`): the
English version when it is public, otherwise the version that exists (slice 018d: a course written
only in Hindi is public in both languages). A course's chapters and lessons are the union of its
versions' trees (`course_tree`, slice 018d research R4): a lesson that exists only in the Hindi
version is listed in its place for English readers too.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any
from uuid import UUID

from django.core.cache import cache
from django.db.models import Q, QuerySet
from wagtail.models import Page

from cms.paths import DEFAULT_LANGUAGE
from core.languages import anchor_of, lead, serve, serve_one

from .models import (
    ChapterPage,
    CoursePage,
    CoursesIndexPage,
    LearningPath,
    LessonPage,
    Subject,
)


def courses_index() -> CoursesIndexPage | None:
    """The English courses section (the section page itself; see `public_courses` for content)."""
    return CoursesIndexPage.objects.live().filter(locale__language_code=DEFAULT_LANGUAGE).first()


def _under_live_sections() -> Q | None:
    sections = list(CoursesIndexPage.objects.live())
    if not sections:
        return None
    under = Q()
    for section in sections:
        under |= Q(path__startswith=section.path, depth=section.depth + 1)
    return under


def course_candidates() -> QuerySet[CoursePage]:
    """Every live course version under a live courses section of its own language."""
    under = _under_live_sections()
    if under is None:
        return CoursePage.objects.none()
    return CoursePage.objects.live().filter(under, lesson_count__gt=0)


def public_courses() -> QuerySet[CoursePage]:
    """One row per public course: English when public, else the version that exists."""
    return lead(course_candidates())


def public_course(slug: str) -> CoursePage | None:
    """The public course at `/courses/{slug}` (English first when two courses share a slug)."""
    found = list(public_courses().filter(slug=slug).select_related("subject", "cover", "locale"))
    found.sort(key=lambda course: course.locale.language_code != DEFAULT_LANGUAGE)
    return found[0] if found else None


# A video lesson is public only while its video can be played (004 FR-016, research R12): this also
# covers workflow approvals and scheduled publishing, which bypass the admin form's publish check.
# 007a: a YouTube video reported deleted, private, unembeddable or blocked is not playable.
PLAYABLE_VIDEO = (Q(video__provider="self") & ~Q(video__stream_path="")) | (
    Q(video__provider="youtube") & ~Q(video__youtube_id="") & Q(video__youtube_available=True)
)


def _left_playlist_keys() -> QuerySet[Any]:
    """Lessons whose video left their linked playlist are hidden, not unpublished (007a R5)."""
    from ytsync.models import ItemState, SyncedItem

    return SyncedItem.objects.filter(state=ItemState.LEFT, lesson_key__isnull=False).values(
        "lesson_key"
    )


# The subquery is compiled into each query that uses it (never evaluated once and cached).
VISIBLE_LESSON = (~Q(kind="video") | PLAYABLE_VIDEO) & ~Q(translation_key__in=_left_playlist_keys())


def _merge(lists: list[list[Any]]) -> list[Any]:
    """One entry per `translation_key`, in the first list's order; an entry found only in a later
    list goes right after the entry that precedes it in its own list (its anchor), or first when it
    has none (research R4). Consecutive extras keep their own order."""
    merged: list[Any] = []
    seen: set[Any] = set()
    for rows in lists:
        insert_at = 0
        for row in rows:
            if row.translation_key in seen:
                insert_at = (
                    next(
                        i
                        for i, kept in enumerate(merged)
                        if kept.translation_key == row.translation_key
                    )
                    + 1
                )
                continue
            merged.insert(insert_at, row)
            seen.add(row.translation_key)
            insert_at += 1
    return merged


def course_versions(course: Page) -> list[CoursePage]:
    """The live versions of a course, `course` first."""
    versions = list(
        CoursePage.objects.live().filter(translation_key=course.translation_key).order_by("pk")
    )
    versions.sort(key=lambda version: version.pk != course.pk)
    return versions or [course]  # a draft being previewed


def course_tree(course: Page) -> list[tuple[ChapterPage, list[LessonPage]]]:
    """The course's public chapters, each with its public lessons, in reading order: the union of
    the course's live versions (research R4). Rows are `course`'s own versions where they exist,
    otherwise the other version's; a chapter without public lessons is left out. Three queries."""
    return course_trees([course])[course.translation_key]


def course_trees(courses: Iterable[Page]) -> dict[Any, list[tuple[ChapterPage, list[LessonPage]]]]:
    """`course_tree` for many courses (translation_key → tree), still three queries."""
    courses = list(courses)
    if not courses:
        return {}
    found = list(
        CoursePage.objects.live().filter(
            translation_key__in={course.translation_key for course in courses}
        )
    )
    versions_of: dict[Any, list[Page]] = {}
    for course in courses:
        own = [version for version in found if version.translation_key == course.translation_key]
        own.sort(key=lambda version: (version.pk != course.pk, version.pk))
        versions_of[course.translation_key] = own or [course]  # a draft being previewed
    under = Q()
    for versions in versions_of.values():
        for version in versions:
            under |= Q(path__startswith=version.path, depth=version.depth + 1)
    chapters = list(ChapterPage.objects.live().filter(under).order_by("path"))
    drafts = _previewed.get()
    if drafts:  # the admin preview places the draft (and its draft parents) in the tree
        version_paths = {version.path for versions in versions_of.values() for version in versions}
        chapters = _with_drafts(chapters, drafts, ChapterPage, version_paths)
    lesson_under = Q()
    for chapter in chapters:
        lesson_under |= Q(path__startswith=chapter.path, depth=chapter.depth + 1)
    lessons_of: dict[str, list[LessonPage]] = {}
    if chapters:
        visible = LessonPage.objects.live().filter(lesson_under).filter(VISIBLE_LESSON)
        for lesson in visible.order_by("path"):
            lessons_of.setdefault(lesson.path[: -Page.steplen], []).append(lesson)
        if drafts:
            for chapter in chapters:
                lessons_of[chapter.path] = _with_drafts(
                    lessons_of.get(chapter.path, []), drafts, LessonPage, {chapter.path}
                )
    trees = {}
    for key, versions in versions_of.items():
        by_version = [
            [chapter for chapter in chapters if chapter.path.startswith(version.path)]
            for version in versions
        ]
        tree = []
        for chapter in _merge(by_version):
            own_lists = [
                lessons_of.get(version_chapter.path, [])
                for version_chapters in by_version
                for version_chapter in version_chapters
                if version_chapter.translation_key == chapter.translation_key
            ]
            chapter_lessons = _merge(own_lists)
            if chapter_lessons:
                tree.append((chapter, chapter_lessons))
        trees[key] = tree
    return trees


# ── Admin preview (slice 018d US3, FR-016) ──────────────────────────────────────────────────

_previewed: ContextVar[tuple[Page, ...]] = ContextVar("courses_previewed", default=())


@contextmanager
def previewing_pages(*pages: Page) -> Iterator[None]:
    """Course trees built inside include these drafts in their place (by path), replacing the
    stored row of the same page; the public checks are skipped for them only."""
    token = _previewed.set(tuple(pages))
    try:
        yield
    finally:
        _previewed.reset(token)


def _with_drafts[P: Page](
    rows: list[P], drafts: tuple[Page, ...], model: type[P], parents: set[str]
) -> list[P]:
    mine = [
        draft
        for draft in drafts
        if isinstance(draft, model) and draft.path[: -Page.steplen] in parents
    ]
    if not mine:
        return rows
    replaced = {draft.pk for draft in mine if draft.pk}
    kept = [row for row in rows if row.pk not in replaced]
    return sorted([*kept, *mine], key=lambda row: row.path)


def public_chapters(course: Page) -> list[ChapterPage]:
    """The course's chapters that hold public lessons, in order (union of its versions)."""
    return [chapter for chapter, _ in course_tree(course)]


def public_lessons(course: Page, chapters: list[ChapterPage] | None = None) -> list[LessonPage]:
    """Public lessons of the course in reading order (chapter order, then lesson order), from every
    live version of the course (slice 018d). `chapters` is accepted for older callers; unused."""
    return [lesson for _, lessons in course_tree(course) for lesson in lessons]


def public_lessons_by_key(keys: Iterable[UUID]) -> dict[UUID, LessonPage]:
    """translation_key → the public lesson (English version first), across courses and languages:
    a live, visible lesson in a live chapter of a public course's live version."""
    lessons = list(
        LessonPage.objects.live()
        .filter(translation_key__in=list(keys))
        .filter(VISIBLE_LESSON)
        .select_related("video", "locale")
    )
    chapter_paths = {lesson.path[: -Page.steplen] for lesson in lessons}
    live_chapters = set(
        ChapterPage.objects.live().filter(path__in=chapter_paths).values_list("path", flat=True)
    )
    course_paths = {path[: -Page.steplen] for path in live_chapters}
    live_courses = set(
        course_candidates().filter(path__in=course_paths).values_list("path", flat=True)
    )
    result: dict[UUID, LessonPage] = {}
    for lesson in sorted(lessons, key=lambda row: row.locale.language_code != DEFAULT_LANGUAGE):
        if (
            lesson.path[: -Page.steplen] in live_chapters
            and lesson.path[: -2 * Page.steplen] in live_courses
        ):
            result.setdefault(lesson.translation_key, lesson)
    return result


PUBLIC_LESSON_CACHE_SECONDS = 60


def lesson_facts(lesson: LessonPage) -> dict[str, Any]:
    video = lesson.video
    return {
        "pk": anchor_of(lesson),  # progress rows point at the item's anchor (slice 018d)
        "kind": lesson.kind,
        "duration": float(video.duration_seconds or 0) if video else 0.0,
    }


def public_lesson_facts(key: UUID) -> dict[str, Any] | None:
    """What a progress report needs about a public lesson, cached (005 research R4): each active
    viewer asks every 15 s. Non-public answers aren't cached; unpublishing takes up to 60 s."""
    cache_key = f"courses:public-lesson:{key}"
    facts: dict[str, Any] | None = cache.get(cache_key)
    if facts is None:
        lesson = public_lessons_by_key([key]).get(key)
        if lesson is None:
            return None
        facts = lesson_facts(lesson)
        cache.set(cache_key, facts, PUBLIC_LESSON_CACHE_SECONDS)
    return facts


def localized_pages(pages: list[Any], language: str) -> dict[Any, tuple[Any, bool]]:
    """translation_key → (page to serve, fallback?): the live version in `language`, else the page
    given, both ways (`core.languages.serve`)."""
    return serve(pages, language)


def localized_page(page: Any, language: str) -> tuple[Any, bool]:
    return serve_one(page, language)


def localized_snippets(objects: list[Any], language: str) -> dict[Any, Any]:
    """translation_key → the object in `language`, else the object given (both ways)."""
    return {key: obj for key, (obj, _) in serve(objects, language).items()}


def localized_snippet(obj: Any, language: str) -> Any:
    if obj is None:
        return None
    return localized_snippets([obj], language)[obj.translation_key]


def public_subjects() -> QuerySet[Subject]:
    """One row per subject that isn't archived, in any language (slice 018d: a subject created only
    in Hindi is listed too)."""
    return lead(Subject.objects.filter(is_archived=False))


def public_paths() -> QuerySet[LearningPath]:
    """One row per published learning path, in any language (slice 018d)."""
    return lead(LearningPath.objects.filter(live=True))
