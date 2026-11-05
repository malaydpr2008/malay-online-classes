from __future__ import annotations

from celery import shared_task
from django.db.models import Count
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
        CoursePage.objects.filter(locale__language_code="en").values(
            "pk", "path", "learners_started"
        )
    )
    if not courses:
        return 0
    length = len(courses[0]["path"])  # courses are siblings: their paths are the same length
    counts = dict(
        LessonProgress.objects.annotate(course_path=Substr("lesson__path", 1, length))
        .values("course_path")
        .annotate(learners=Count("user", distinct=True))
        .values_list("course_path", "learners")
    )
    changed = 0
    for course in courses:
        learners = counts.get(course["path"], 0)
        if learners != course["learners_started"]:
            CoursePage.objects.filter(pk=course["pk"]).update(learners_started=learners)
            changed += 1
    return changed
