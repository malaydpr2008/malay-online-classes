"""Course totals and website refresh on content changes (research R4, R15).

Page publish/unpublish/move/delete already refresh the website through `cms.signals`.
"""

from __future__ import annotations

import logging
from typing import Any

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from wagtail.signals import page_published, page_unpublished, post_page_move

from cms import revalidate

from . import totals
from .models import (
    ChapterPage,
    CoursePage,
    Instructor,
    LearningPath,
    LessonPage,
    PathItem,
    Subject,
    Tag,
    course_of,
)

logger = logging.getLogger(__name__)
STRUCTURE = (CoursePage, ChapterPage, LessonPage)
SNIPPETS = (Subject, Tag, Instructor, LearningPath, PathItem)


def _course(page: Any) -> Any:
    return page if isinstance(page, CoursePage) else course_of(page)


@receiver(page_published)
@receiver(page_unpublished)
def structure_changed(sender: Any, instance: Any, **kwargs: Any) -> None:
    page = instance.specific
    if isinstance(page, STRUCTURE):
        totals.recompute(_course(page))


@receiver(post_page_move)
def structure_moved(sender: Any, instance: Any, **kwargs: Any) -> None:
    if not isinstance(instance.specific, STRUCTURE):
        return
    for parent in (kwargs.get("parent_page_before"), kwargs.get("parent_page_after")):
        if parent is not None:
            totals.recompute(_course(parent.specific))


@receiver(post_delete)
def structure_deleted(sender: Any, instance: Any, **kwargs: Any) -> None:
    if isinstance(instance, (ChapterPage, LessonPage)):
        try:
            totals.recompute(course_of(instance))
        except Exception:  # the whole course may be going away in the same delete
            logger.debug("courses: totals skipped for deleted page %s", instance.pk, exc_info=True)
    elif isinstance(instance, SNIPPETS):
        revalidate.schedule()


@receiver(post_save)
def snippet_saved(sender: Any, instance: Any, **kwargs: Any) -> None:
    if isinstance(instance, SNIPPETS):
        revalidate.schedule()
