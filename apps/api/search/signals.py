"""Keeping search in step with publishing (slice 010, FR-023, research R8).

The changed item is re-indexed right after the commit (word data at once); its embedding follows
from the worker. Changes that touch many items (a course or chapter and its lessons, a renamed
subject or tag, a video that became unavailable, a lesson that left its playlist) re-index them in a
task. Reads never trust the index for visibility (R7): a missed signal leaves a stale row, no leak.
"""

from __future__ import annotations

import logging
from typing import Any
from uuid import UUID

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from wagtail.models import Page
from wagtail.signals import page_published, page_unpublished, post_page_move

from blog.models import ArticlePage, Author, BlogCategory, BlogIndexPage
from cms.paths import DEFAULT_LANGUAGE
from courses.models import ChapterPage, CoursePage, LearningPath, LessonPage, Subject, Tag
from qa.models import QuestionPage

from . import indexing, tasks
from .models import Kind

log = logging.getLogger(__name__)
KINDS: dict[type, str] = {
    CoursePage: Kind.COURSE.value,
    LessonPage: Kind.LESSON.value,
    QuestionPage: Kind.QUESTION.value,
    ArticlePage: Kind.ARTICLE.value,
}


def _article_keys(**filters: Any) -> list[UUID]:
    return list(
        ArticlePage.objects.filter(**filters).values_list("translation_key", flat=True).distinct()
    )


def _index_now(kind: str, key: UUID) -> None:
    def run() -> None:
        try:
            indexing.index_item(kind, key)
        except Exception:  # never fail a publish because of search; the next rebuild repairs it
            log.exception("search: indexing %s %s failed", kind, key)

    indexing.after_commit(run)


def _lesson_keys_under(page: Page) -> list[UUID]:
    """English lessons below a course or chapter (keys are shared by every language)."""
    source = page if page.locale.language_code == DEFAULT_LANGUAGE else _english(page)
    if source is None:
        return []
    return list(LessonPage.objects.descendant_of(source).values_list("translation_key", flat=True))


def _english(page: Page) -> Page | None:
    return (
        type(page)
        .objects.filter(
            translation_key=page.translation_key, locale__language_code=DEFAULT_LANGUAGE
        )
        .first()
    )


def _page_changed(page: Page) -> None:
    kind = KINDS.get(type(page))
    if kind is not None:
        _index_now(kind, page.translation_key)
    if isinstance(page, (CoursePage, ChapterPage)):
        # lessons carry the course title and follow its visibility
        tasks.schedule_reindex(Kind.LESSON.value, _lesson_keys_under(page))
    if isinstance(page, BlogIndexPage):
        # a draft blog hides its articles (slice 018); publishing it shows them
        tasks.schedule_reindex(Kind.ARTICLE.value, _article_keys())


@receiver(page_published)
@receiver(page_unpublished)
def page_changed(sender: Any, instance: Any, **kwargs: Any) -> None:
    _page_changed(instance.specific)


@receiver(post_page_move)
def page_moved(sender: Any, instance: Any, **kwargs: Any) -> None:
    _page_changed(instance.specific)


@receiver(post_delete)
def deleted(sender: Any, instance: Any, **kwargs: Any) -> None:
    kind = KINDS.get(type(instance))
    if kind is not None:
        key = instance.translation_key
        indexing.after_commit(lambda: indexing.index_item(kind, key))  # removes it when gone
    elif isinstance(instance, LearningPath):
        key = instance.translation_key
        indexing.after_commit(lambda: indexing.index_item(Kind.PATH.value, key))


@receiver(post_save)
def snippet_saved(sender: Any, instance: Any, **kwargs: Any) -> None:
    if kwargs.get("raw"):
        return  # fixtures
    if isinstance(instance, LearningPath):
        _index_now(Kind.PATH.value, instance.translation_key)
    elif isinstance(instance, Subject):
        courses = CoursePage.objects.filter(subject__translation_key=instance.translation_key)
        questions = QuestionPage.objects.filter(subject__translation_key=instance.translation_key)
        tasks.schedule_reindex(
            Kind.COURSE.value, list(courses.values_list("translation_key", flat=True))
        )
        tasks.schedule_reindex(
            Kind.QUESTION.value, list(questions.values_list("translation_key", flat=True))
        )
    elif isinstance(instance, (BlogCategory, Author)):
        field = "category" if isinstance(instance, BlogCategory) else "article_authors__author"
        keys = _article_keys(**{f"{field}__translation_key": instance.translation_key})
        tasks.schedule_reindex(Kind.ARTICLE.value, keys)
    elif isinstance(instance, Tag):
        tasks.schedule_reindex(
            Kind.ARTICLE.value,
            _article_keys(article_tags__tag__translation_key=instance.translation_key),
        )
        courses = CoursePage.objects.filter(
            course_tags__tag__translation_key=instance.translation_key
        )
        questions = QuestionPage.objects.filter(
            question_tags__tag__translation_key=instance.translation_key
        )
        tasks.schedule_reindex(
            Kind.COURSE.value, list(courses.values_list("translation_key", flat=True))
        )
        tasks.schedule_reindex(
            Kind.QUESTION.value, list(questions.values_list("translation_key", flat=True))
        )
    elif type(instance).__name__ == "VideoAsset" and not kwargs.get("created"):
        # availability or readiness changed: lessons and Questions using it may appear or disappear
        lessons = LessonPage.objects.filter(video=instance, locale__language_code=DEFAULT_LANGUAGE)
        questions = QuestionPage.objects.filter(
            video=instance, locale__language_code=DEFAULT_LANGUAGE
        )
        tasks.schedule_reindex(
            Kind.LESSON.value, list(lessons.values_list("translation_key", flat=True))
        )
        tasks.schedule_reindex(
            Kind.QUESTION.value, list(questions.values_list("translation_key", flat=True))
        )
    elif type(instance).__name__ == "SyncedItem" and instance.lesson_key is not None:
        # a lesson whose video left (or rejoined) its playlist is hidden (or shown), not unpublished
        _index_now(Kind.LESSON.value, instance.lesson_key)
