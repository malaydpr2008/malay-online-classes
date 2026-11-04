"""Course progress is derived, never stored (FR-012, FR-021): only public lessons count."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from functools import reduce
from operator import or_
from typing import Any

from django.db.models import Q
from wagtail.models import Page

from accounts.models import User
from courses.models import ChapterPage, CoursePage, LessonPage
from courses.paths import lesson_path
from courses.public import VISIBLE_LESSON, localized_pages

from .models import LessonProgress

IN_PROGRESS = "in_progress"
COMPLETED = "completed"
NOT_STARTED = "not_started"


@dataclass
class CourseProgress:
    course: CoursePage
    lessons: list[LessonPage]
    rows: dict[int, LessonProgress]  # lesson pk → the user's row, public lessons only
    completed: int = 0
    resume: LessonPage | None = None
    last_touched_at: datetime | None = None
    status: str = NOT_STARTED

    @property
    def total(self) -> int:
        return len(self.lessons)

    @property
    def percent(self) -> int:
        """Whole percent, rounded down: 100 only when every public lesson is complete."""
        return self.completed * 100 // self.total if self.total else 0


def _public_lessons_of(courses: list[CoursePage]) -> dict[str, list[LessonPage]]:
    """Course path → its public lessons in reading order (`public_lessons`, many courses)."""
    under = reduce(or_, (Q(path__startswith=course.path) for course in courses))
    chapters = set(ChapterPage.objects.live().filter(under).values_list("path", flat=True))
    lessons = LessonPage.objects.live().filter(under).filter(VISIBLE_LESSON).order_by("path")
    by_course: dict[str, list[LessonPage]] = {}
    for lesson in lessons:
        chapter = lesson.path[: -Page.steplen]
        if chapter in chapters:
            by_course.setdefault(chapter[: -Page.steplen], []).append(lesson)
    return by_course


def _resume(lessons: list[LessonPage], rows: dict[int, LessonProgress]) -> LessonPage | None:
    """The last lesson touched; if complete, the next unfinished after it; if none, the first."""
    if not lessons:
        return None
    if not rows:
        return lessons[0]
    last = max(rows.values(), key=lambda row: row.last_touched_at)
    if last.completed_at is None:
        return next(lesson for lesson in lessons if lesson.pk == last.lesson_id)
    order = [lesson.pk for lesson in lessons]
    for lesson in lessons[order.index(last.lesson_id) + 1 :]:
        row = rows.get(lesson.pk)
        if row is None or row.completed_at is None:
            return lesson
    return lessons[0]


def course_progress(user: User, courses: list[CoursePage]) -> list[CourseProgress]:
    """Progress for English public courses, in the given order (a fixed number of queries)."""
    if not courses:
        return []
    lessons_by_course = _public_lessons_of(courses)
    pks = [lesson.pk for lessons in lessons_by_course.values() for lesson in lessons]
    rows = {
        row.lesson_id: row for row in LessonProgress.objects.filter(user=user, lesson_id__in=pks)
    }
    results = []
    for course in courses:
        lessons = lessons_by_course.get(course.path, [])
        own = {lesson.pk: rows[lesson.pk] for lesson in lessons if lesson.pk in rows}
        item = CourseProgress(course=course, lessons=lessons, rows=own)
        item.completed = sum(1 for row in own.values() if row.completed_at is not None)
        item.resume = _resume(lessons, own)
        if own:
            item.last_touched_at = max(row.last_touched_at for row in own.values())
            done = item.completed == len(lessons)
            item.status = COMPLETED if done else IN_PROGRESS
        results.append(item)
    return results


def summary_payloads(items: list[CourseProgress], language: str) -> list[dict[str, Any]]:
    """API shape of many CourseProgress, with the resume lessons served in `language`."""
    resumes = [item.resume for item in items if item.resume is not None]
    served = localized_pages(resumes, language)
    payloads = []
    for item in items:
        resume = None
        if item.resume is not None:
            resume = {
                "key": item.resume.translation_key,
                "title": served[item.resume.translation_key][0].title,
                "path": lesson_path(item.resume, item.course),
            }
        payloads.append(
            {
                "course_key": item.course.translation_key,
                "completed": item.completed,
                "total": item.total,
                "percent": item.percent,
                "status": item.status,
                "last_touched_at": item.last_touched_at,
                "resume": resume,
            }
        )
    return payloads


def lesson_state(row: LessonProgress, lesson_key: Any) -> dict[str, Any]:
    return {
        "lesson_key": lesson_key,
        "position": row.position,
        "percent": row.percent,
        "completed_at": row.completed_at,
        "last_touched_at": row.last_touched_at,
    }
