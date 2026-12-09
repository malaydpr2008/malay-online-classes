"""Saved courses and lessons (US5, FR-025). Generic by design (docs/03); only these two are exposed.
Unpublished items are left out of the list and return with their page; deleted pages take their
bookmarks with them (signals.py). Rows point at the item's anchor, its first-created version
(`core.languages.anchors`, slice 018d)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from django.contrib.contenttypes.models import ContentType
from wagtail.models import Page

from accounts.models import User
from core.languages import anchor_of, anchors
from courses.api import card_queryset, course_cards
from courses.models import CoursePage, LessonPage
from courses.paths import lesson_path
from courses.public import localized_pages, public_courses, public_lessons_by_key

from .lists import paged
from .models import Bookmark

COURSE = "course"
LESSON = "lesson"
KINDS = (COURSE, LESSON)


def _content_types() -> dict[int, str]:
    return {
        ContentType.objects.get_for_model(CoursePage).pk: COURSE,
        ContentType.objects.get_for_model(LessonPage).pk: LESSON,
    }


def target(kind: str, key: UUID) -> tuple[ContentType, int] | None:
    """The public page a key points at, if any."""
    if kind == COURSE:
        course = public_courses().filter(translation_key=key).first()
        if course is None:
            return None
        return (ContentType.objects.get_for_model(CoursePage), anchor_of(course))
    lesson = public_lessons_by_key([key]).get(key)
    return (ContentType.objects.get_for_model(LessonPage), anchor_of(lesson)) if lesson else None


def save(user: User, kind: str, key: UUID) -> bool:
    found = target(kind, key)
    if found is None:
        return False
    Bookmark.objects.get_or_create(user=user, content_type=found[0], object_id=found[1])
    return True


def unsave(user: User, kind: str, key: UUID) -> None:
    """Works for an unpublished item too: a learner can always remove what they saved."""
    model: Any = CoursePage if kind == COURSE else LessonPage
    pages = model.objects.filter(translation_key=key).values_list("pk", flat=True)  # any language
    Bookmark.objects.filter(
        user=user,
        content_type=ContentType.objects.get_for_model(model),
        object_id__in=list(pages),
    ).delete()


def saved_in_course(user: User, course: CoursePage, lesson_keys: dict[int, UUID]) -> dict[str, Any]:
    """Which of this course and its public lessons (pk → key) the user saved."""
    types = {name: pk for pk, name in _content_types().items()}
    rows = Bookmark.objects.filter(user=user)
    by_anchor = {pk: key for key, pk in anchors(LessonPage, lesson_keys.values()).items()}
    return {
        "saved": rows.filter(content_type_id=types[COURSE], object_id=anchor_of(course)).exists(),
        "saved_lessons": [
            by_anchor[pk]
            for pk in rows.filter(
                content_type_id=types[LESSON], object_id__in=list(by_anchor)
            ).values_list("object_id", flat=True)
        ],
    }


def saved_items(user: User, page: int, language: str) -> dict[str, Any]:
    types = _content_types()
    rows = list(
        Bookmark.objects.filter(user=user, content_type_id__in=list(types)).order_by(
            "-created_at", "-pk"
        )
    )
    course_ids = [row.object_id for row in rows if types[row.content_type_id] == COURSE]
    lesson_ids = [row.object_id for row in rows if types[row.content_type_id] == LESSON]
    # rows point at anchors (any language); the public versions are found by key
    course_keys = dict(
        CoursePage.objects.filter(pk__in=course_ids).values_list("pk", "translation_key")
    )
    lesson_keys = dict(
        LessonPage.objects.filter(pk__in=lesson_ids).values_list("pk", "translation_key")
    )
    lessons: dict[Any, LessonPage] = public_lessons_by_key(lesson_keys.values())
    parent_paths = {lesson.path[: -2 * Page.steplen] for lesson in lessons.values()}
    parent_keys = dict(
        CoursePage.objects.filter(path__in=parent_paths).values_list("path", "translation_key")
    )
    wanted = set(course_keys.values()) | set(parent_keys.values())
    courses = list(card_queryset(public_courses().filter(translation_key__in=wanted)))
    by_key = {course.translation_key: course for course in courses}

    visible: list[tuple[Bookmark, CoursePage, LessonPage | None]] = []
    for row in rows:
        if types[row.content_type_id] == COURSE:
            course = by_key.get(course_keys.get(row.object_id))
            if course is not None:
                visible.append((row, course, None))
        elif (lesson := lessons.get(lesson_keys.get(row.object_id))) is not None:
            parent = by_key.get(parent_keys.get(lesson.path[: -2 * Page.steplen]))
            if parent is not None:
                visible.append((row, parent, lesson))

    window, next_page = paged(visible, page)
    unique = list({course.pk: course for _, course, _ in window}.values())
    cards = {card["key"]: card for card in course_cards(unique, language)}
    served = localized_pages([lesson for _, _, lesson in window if lesson is not None], language)
    results = []
    for row, course, lesson in window:
        results.append(
            {
                "type": LESSON if lesson else COURSE,
                "key": lesson.translation_key if lesson else course.translation_key,
                "saved_at": row.created_at,
                "course": cards[course.translation_key],
                "lesson": (
                    {
                        "key": lesson.translation_key,
                        "title": served[lesson.translation_key][0].title,
                        "path": lesson_path(lesson, course),
                    }
                    if lesson
                    else None
                ),
            }
        )
    return {"count": len(visible), "page": page, "next_page": next_page, "results": results}
