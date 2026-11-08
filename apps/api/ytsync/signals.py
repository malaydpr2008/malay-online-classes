"""Keep sync items honest when the website deletes a synced lesson (FR-013)."""

from __future__ import annotations

from typing import Any

from django.db.models.signals import pre_delete
from django.dispatch import receiver

from courses.models import LessonPage

from .models import ItemState, SyncedItem


@receiver(pre_delete, sender=LessonPage)
def lesson_deleted(sender: Any, instance: LessonPage, **kwargs: Any) -> None:
    SyncedItem.objects.filter(
        lesson_id=instance.pk, state__in=[ItemState.PRESENT, ItemState.LEFT]
    ).update(state=ItemState.DELETED_ON_SITE, lesson=None)
