"""What Visitors may see (FR-010, FR-017, research R4). The API reads course content only here.

Public course = live English CoursePage under the live courses section, with at least one public
lesson (a live lesson in a live chapter). Translations are looked up from the English source.
"""

from __future__ import annotations

from typing import Any

from django.db.models import Q, QuerySet
from wagtail.models import Page

from cms.paths import DEFAULT_LANGUAGE

from .models import (
    ChapterPage,
    CoursePage,
    CoursesIndexPage,
    LearningPath,
    LessonPage,
    Subject,
)


def courses_index() -> CoursesIndexPage | None:
    return CoursesIndexPage.objects.live().filter(locale__language_code=DEFAULT_LANGUAGE).first()


def public_courses() -> QuerySet[CoursePage]:
    index = courses_index()
    if index is None:
        return CoursePage.objects.none()
    return (
        CoursePage.objects.live()
        .child_of(index)
        .filter(locale__language_code=DEFAULT_LANGUAGE, lesson_count__gt=0)
    )


def public_course(slug: str) -> CoursePage | None:
    return public_courses().filter(slug=slug).select_related("subject", "cover").first()


def public_chapters(course: Page) -> list[ChapterPage]:
    return list(ChapterPage.objects.live().child_of(course).order_by("path"))


# A video lesson is public only while its video can be played (004 FR-016, research R12): this also
# covers workflow approvals and scheduled publishing, which bypass the admin form's publish check.
PLAYABLE_VIDEO = (Q(video__provider="self") & ~Q(video__stream_path="")) | (
    Q(video__provider="youtube") & ~Q(video__youtube_id="")
)
VISIBLE_LESSON = ~Q(kind="video") | PLAYABLE_VIDEO


def public_lessons(course: Page, chapters: list[ChapterPage] | None = None) -> list[LessonPage]:
    """Live lessons of live chapters, in reading order (chapter order, then lesson order)."""
    chapters = public_chapters(course) if chapters is None else chapters
    live_chapter_paths = {chapter.path for chapter in chapters}
    lessons = (
        LessonPage.objects.live().descendant_of(course).filter(VISIBLE_LESSON).order_by("path")
    )
    return [lesson for lesson in lessons if lesson.path[: -Page.steplen] in live_chapter_paths]


def localized_pages(pages: list[Any], language: str) -> dict[Any, tuple[Any, bool]]:
    """translation_key → (page to serve, fallback?): the live translation, else the English page."""
    if language == DEFAULT_LANGUAGE or not pages:
        return {page.translation_key: (page, False) for page in pages}
    result = {page.translation_key: (page, True) for page in pages}
    model = type(pages[0])
    translations = model.objects.live().filter(
        translation_key__in=list(result), locale__language_code=language
    )
    for translation in translations:
        result[translation.translation_key] = (translation, False)
    return result


def localized_page(page: Any, language: str) -> tuple[Any, bool]:
    return localized_pages([page], language)[page.translation_key]


def localized_snippets(objects: list[Any], language: str) -> dict[Any, Any]:
    """translation_key → the object in `language` (or the original when not translated)."""
    result = {obj.translation_key: obj for obj in objects if obj is not None}
    if language == DEFAULT_LANGUAGE or not result:
        return result
    model = type(next(iter(result.values())))
    translations = model.objects.filter(
        translation_key__in=list(result), locale__language_code=language
    )
    if any(f.name == "live" for f in model._meta.get_fields()):
        translations = translations.filter(live=True)  # draftable snippets: published only
    for obj in translations:
        result[obj.translation_key] = obj
    return result


def localized_snippet(obj: Any, language: str) -> Any:
    if obj is None:
        return None
    return localized_snippets([obj], language)[obj.translation_key]


def public_subjects() -> QuerySet[Subject]:
    return Subject.objects.filter(locale__language_code=DEFAULT_LANGUAGE, is_archived=False)


def public_paths() -> QuerySet[LearningPath]:
    return LearningPath.objects.filter(locale__language_code=DEFAULT_LANGUAGE, live=True)
