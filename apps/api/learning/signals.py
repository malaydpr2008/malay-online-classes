"""Generic relations don't cascade: a deleted page takes its bookmarks with it (data-model.md)."""

from __future__ import annotations

from typing import Any

from django.contrib.contenttypes.models import ContentType
from django.db.models.signals import post_delete
from django.dispatch import receiver

from courses.models import CoursePage, LessonPage

from .models import Bookmark


@receiver(post_delete, sender=CoursePage)
@receiver(post_delete, sender=LessonPage)
def delete_bookmarks(sender: Any, instance: Any, **_: Any) -> None:
    content_type = ContentType.objects.get_for_model(sender)
    Bookmark.objects.filter(content_type=content_type, object_id=instance.pk).delete()
