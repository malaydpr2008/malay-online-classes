"""Generic relations don't cascade: a deleted page takes its bookmarks with it (data-model.md)."""

from __future__ import annotations

from typing import Any

from django.contrib.contenttypes.models import ContentType
from django.db.models.signals import post_delete, pre_delete
from django.dispatch import receiver

from core.languages import next_anchor
from courses.models import CoursePage, LessonPage

from .models import Bookmark, LessonProgress


@receiver(post_delete, sender=CoursePage)
@receiver(post_delete, sender=LessonPage)
def delete_bookmarks(sender: Any, instance: Any, **_: Any) -> None:
    """Bookmarks of a deleted anchor move to the item's next version (slice 018d)."""
    content_type = ContentType.objects.get_for_model(sender)
    rows = Bookmark.objects.filter(content_type=content_type, object_id=instance.pk)
    successor = next_anchor(instance)
    if successor is not None:
        rows.update(object_id=successor)
    else:
        rows.delete()


@receiver(pre_delete, sender=LessonPage)
def keep_progress(sender: Any, instance: Any, **_: Any) -> None:
    """Progress rows point at the lesson's anchor; before it is deleted (which would cascade), they
    move to the next version if there is one (slice 018d)."""
    successor = next_anchor(instance)
    if successor is not None:
        LessonProgress.objects.filter(lesson_id=instance.pk).update(lesson_id=successor)
