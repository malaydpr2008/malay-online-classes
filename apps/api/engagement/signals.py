"""Generic relations don't cascade: a deleted page takes its likes and comments with it. A changed
site setting takes effect at once on this process, and within 60 s elsewhere."""

from __future__ import annotations

from typing import Any

from django.contrib.contenttypes.models import ContentType
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from cms.models import SiteSettings
from courses.models import CoursePage, LessonPage

from .likes import clear_threshold
from .models import Comment, Like


@receiver(post_delete, sender=CoursePage)
@receiver(post_delete, sender=LessonPage)
def delete_engagement(sender: Any, instance: Any, **_: Any) -> None:
    content_type = ContentType.objects.get_for_model(sender)
    Like.objects.filter(content_type=content_type, object_id=instance.pk).delete()
    Comment.objects.filter(content_type=content_type, object_id=instance.pk).delete()


@receiver(post_save, sender=SiteSettings)
def settings_saved(**_: Any) -> None:
    clear_threshold()
