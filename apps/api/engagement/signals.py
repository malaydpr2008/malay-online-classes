"""Generic relations don't cascade: a deleted page takes its likes and comments with it. A changed
site setting takes effect at once on this process, and within 60 s elsewhere."""

from __future__ import annotations

from typing import Any

from django.contrib.contenttypes.models import ContentType
from django.db.models.signals import post_delete, post_save, pre_delete
from django.dispatch import receiver

from accounts.models import User
from cms.models import SiteSettings
from core.languages import next_anchor
from courses.models import CoursePage, LessonPage
from qa.models import QuestionPage

from .likes import clear_threshold
from .models import Comment, Like


@receiver(post_delete, sender=CoursePage)
@receiver(post_delete, sender=LessonPage)
@receiver(post_delete, sender=QuestionPage)
def delete_engagement(sender: Any, instance: Any, **_: Any) -> None:
    """Rows of a deleted anchor move to the item's next version (slice 018d); with none left, the
    item is gone and so are they."""
    content_type = ContentType.objects.get_for_model(sender)
    rows = {"content_type": content_type, "object_id": instance.pk}
    successor = next_anchor(instance)
    if successor is not None:
        Like.objects.filter(**rows).update(object_id=successor)
        Comment.objects.filter(**rows).update(object_id=successor)
        return
    Like.objects.filter(**rows).delete()
    Comment.objects.filter(**rows).delete()


@receiver(pre_delete, sender=User)
def forget_user(instance: Any, **_: Any) -> None:
    """Covers the purge and an admin delete: text never outlives its author (research R16)."""
    from .privacy import forget

    forget(instance)


@receiver(post_save, sender=SiteSettings)
def settings_saved(**_: Any) -> None:
    clear_threshold()
