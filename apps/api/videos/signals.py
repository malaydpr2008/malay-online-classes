"""Keep content in step with its videos (FR-012, FR-013).

A saved asset (processing finished, provider switch, YouTube duration, poster) refreshes the
durations of the lessons using it, their course totals, and the website (002 revalidation).
"""

from __future__ import annotations

import math
from typing import Any

from django.db.models.signals import post_save
from django.dispatch import receiver

from cms import revalidate

from .models import VideoAsset

WATCHED = {
    "provider", "duration_seconds", "stream_path", "poster", "status", "youtube_id",
    "youtube_available",
}  # fmt: skip


@receiver(post_save, sender=VideoAsset)
def video_changed(
    sender: Any, instance: VideoAsset, update_fields: Any = None, **kwargs: Any
) -> None:
    if kwargs.get("created"):
        return
    if update_fields is not None and not (set(update_fields) & WATCHED):
        return  # progress/heartbeat writes while processing
    from courses import totals
    from courses.models import LessonPage, course_of

    lessons = LessonPage.objects.filter(video=instance)
    if instance.duration_seconds:
        minutes = max(1, math.ceil(instance.duration_seconds / 60))
        lessons.exclude(duration_minutes=minutes).update(duration_minutes=minutes)
    for course in {course_of(lesson) for lesson in lessons if lesson.live}:
        totals.recompute(course)
    if instance.status == "ready" or update_fields is None:
        revalidate.schedule()
