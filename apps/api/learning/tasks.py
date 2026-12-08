from __future__ import annotations

from typing import Any

from celery import shared_task
from django.db.models.functions import Substr

from courses.models import CoursePage

from .models import LessonProgress


@shared_task(name="learning.refresh_course_counts", ignore_result=True)
def refresh_course_counts() -> int:
    """How many learners have started each course, for Most watched (FR-024a, research R11).

    Daily, not on each report. The number only orders the catalog and is never served. Returns the
    number of courses that changed.
    """
    courses = list(
        # every language version (slice 018d: a course written only in Hindi has learners too)
        CoursePage.objects.values("pk", "path", "translation_key", "learners_started")
    )
    if not courses:
        return 0
    length = len(courses[0]["path"])  # courses are siblings: their paths are the same length
    key_of = {course["path"]: course["translation_key"] for course in courses}
    # records point at a lesson's anchor, in any version of its course: count users per item
    users: dict[Any, set[int]] = {}
    pairs = (
        LessonProgress.objects.annotate(course_path=Substr("lesson__path", 1, length))
        .values_list("course_path", "user_id")
        .distinct()
    )
    for course_path, user_id in pairs.iterator(chunk_size=5000):
        if course_path in key_of:
            users.setdefault(key_of[course_path], set()).add(user_id)
    changed = 0
    for course in courses:
        learners = len(users.get(course["translation_key"], ()))
        if learners != course["learners_started"]:
            CoursePage.objects.filter(pk=course["pk"]).update(learners_started=learners)
            changed += 1
    return changed
