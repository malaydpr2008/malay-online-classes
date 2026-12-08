"""My Learning and "Continue learning" (FR-020-FR-024). Only public content is listed; records of
anything unpublished stay in the database and return with it."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from wagtail.models import Page

from accounts.models import User
from courses.api import card_queryset, course_cards
from courses.models import CoursePage, LearningPath, PathItem
from courses.paths import course_path, learning_path_path
from courses.public import localized_snippets, public_courses, public_paths

from .models import LessonProgress
from .progress import COMPLETED, IN_PROGRESS, CourseProgress, course_progress, summary_payloads

CONTINUE_LIMIT = 6
PAGE_SIZE = 12


def _started_courses(user: User) -> list[CoursePage]:
    """The public courses this user has at least one lesson record in (records point at a lesson's
    anchor, which may sit in any language version of its course: slice 018d)."""
    paths = LessonProgress.objects.filter(user=user).values_list("lesson__path", flat=True)
    course_paths = {path[: -2 * Page.steplen] for path in paths}
    keys = CoursePage.objects.filter(path__in=course_paths).values("translation_key")
    return list(card_queryset(public_courses().filter(translation_key__in=keys)))


def _newest_first(items: list[CourseProgress]) -> list[CourseProgress]:
    never = datetime.min.replace(tzinfo=UTC)
    return sorted(items, key=lambda item: item.last_touched_at or never, reverse=True)


def _with_cards(items: list[CourseProgress], language: str) -> list[dict[str, Any]]:
    cards = course_cards([item.course for item in items], language)
    summaries = summary_payloads(items, language)
    pairs = zip(cards, summaries, strict=True)
    return [{"course": card, "progress": summary} for card, summary in pairs]


def continue_learning(user: User, language: str) -> list[dict[str, Any]]:
    items = course_progress(user, _started_courses(user))
    active = _newest_first([item for item in items if item.status == IN_PROGRESS])
    return _with_cards(active[:CONTINUE_LIMIT], language)


def paged(rows: list[Any], page: int) -> tuple[list[Any], int | None]:
    """One page of `rows`, and the next page's number if there is one."""
    start = (page - 1) * PAGE_SIZE
    return rows[start : start + PAGE_SIZE], page + 1 if start + PAGE_SIZE < len(rows) else None


def learning_courses(user: User, status: str, page: int, language: str) -> dict[str, Any]:
    items = course_progress(user, _started_courses(user))
    matching = _newest_first([item for item in items if item.status == status])
    rows, next_page = paged(matching, page)
    return {
        "count": len(matching),
        "page": page,
        "next_page": next_page,
        "results": _with_cards(rows, language),
    }


def progress_for_keys(user: User, keys: list[Any], language: str) -> list[dict[str, Any]]:
    """Summaries for course cards: courses without progress are left out."""
    courses = list(public_courses().filter(translation_key__in=keys))
    started = [item for item in course_progress(user, courses) if item.rows]
    return summary_payloads(started, language)


def _path_payload(
    path: LearningPath,
    items: list[PathItem],
    progress: dict[Any, CourseProgress],  # course key → progress
    language: str,
) -> dict[str, Any]:
    served = localized_snippets([path], language)[path.translation_key]
    keys = [item.course.translation_key for item in items]
    steps = [progress[key] for key in keys if key in progress]
    unfinished = next((step for step in steps if step.status != COMPLETED), None)
    return {
        "key": path.translation_key,
        "title": served.title,
        "path": learning_path_path(path),
        "courses": [
            {"course_key": step.course.translation_key, "progress": summary}
            for step, summary in zip(steps, summary_payloads(steps, language), strict=True)
        ],
        "next_course": (
            {
                "key": unfinished.course.translation_key,
                "path": course_path(unfinished.course),
            }
            if unfinished
            else None
        ),
    }


def _path_items(paths: list[LearningPath]) -> dict[int, list[PathItem]]:
    by_path: dict[int, list[PathItem]] = {}
    rows = PathItem.objects.filter(path__in=paths).select_related("course").order_by("sort_order")
    for item in rows:
        by_path.setdefault(item.path_id, []).append(item)
    return by_path


def learning_paths(user: User, page: int, language: str) -> dict[str, Any]:
    started = {course.translation_key for course in _started_courses(user)}
    paths = list(
        public_paths()
        .filter(items__course__translation_key__in=started)
        .distinct()
        .order_by("title")
    )
    by_path = _path_items(paths)
    keys = {item.course.translation_key for items in by_path.values() for item in items}
    public = list(public_courses().filter(translation_key__in=keys))
    progress = {item.course.translation_key: item for item in course_progress(user, public)}
    rows, next_page = paged(paths, page)
    return {
        "count": len(paths),
        "page": page,
        "next_page": next_page,
        "results": [
            _path_payload(path, by_path.get(path.pk, []), progress, language) for path in rows
        ],
    }


def learning_path(user: User, key: Any, language: str) -> dict[str, Any] | None:
    path = public_paths().filter(translation_key=key).first()
    if path is None:
        return None
    items = _path_items([path]).get(path.pk, [])
    keys = [item.course.translation_key for item in items]
    public = list(public_courses().filter(translation_key__in=keys))
    progress = {item.course.translation_key: item for item in course_progress(user, public)}
    return _path_payload(path, items, progress, language)
