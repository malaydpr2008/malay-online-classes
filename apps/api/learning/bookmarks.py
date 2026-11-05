"""Saved courses and lessons (US5, FR-025). Generic by design (docs/03); only these two are exposed.
Unpublished items are left out of the list and return with their page; deleted pages take their
bookmarks with them (signals.py)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from django.contrib.contenttypes.models import ContentType
from wagtail.models import Page

from accounts.models import User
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
        return (ContentType.objects.get_for_model(CoursePage), course.pk) if course else None
    lesson = public_lessons_by_key([key]).get(key)
    return (ContentType.objects.get_for_model(LessonPage), lesson.pk) if lesson else None


def save(user: User, kind: str, key: UUID) -> bool:
    found = target(kind, key)
    if found is None:
        return False
    Bookmark.objects.get_or_create(user=user, content_type=found[0], object_id=found[1])
    return True


def unsave(user: User, kind: str, key: UUID) -> None:
    """Works for an unpublished item too: a learner can always remove what they saved."""
    model: Any = CoursePage if kind == COURSE else LessonPage
    page = model.objects.filter(translation_key=key, locale__language_code="en").first()
    if page is not None:
        Bookmark.objects.filter(
            user=user,
            content_type=ContentType.objects.get_for_model(model),
            object_id=page.pk,
        ).delete()


def saved_in_course(user: User, course: CoursePage, lesson_keys: dict[int, UUID]) -> dict[str, Any]:
    """Which of this course and its public lessons (pk → key) the user saved."""
    types = {name: pk for pk, name in _content_types().items()}
    rows = Bookmark.objects.filter(user=user)
    return {
        "saved": rows.filter(content_type_id=types[COURSE], object_id=course.pk).exists(),
        "saved_lessons": [
            lesson_keys[pk]
            for pk in rows.filter(
                content_type_id=types[LESSON], object_id__in=list(lesson_keys)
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
    lesson_keys = LessonPage.objects.filter(pk__in=lesson_ids).values_list(
        "translation_key", flat=True
    )
    lessons = {lesson.pk: lesson for lesson in public_lessons_by_key(lesson_keys).values()}
    parent_paths = {lesson.path[: -2 * Page.steplen] for lesson in lessons.values()}
    courses = list(card_queryset(public_courses().filter(pk__in=course_ids)))
    parents = list(card_queryset(public_courses().filter(path__in=parent_paths)))
    by_pk = {course.pk: course for course in courses}
    by_path = {course.path: course for course in parents}

    visible: list[tuple[Bookmark, CoursePage, LessonPage | None]] = []
    for row in rows:
        if types[row.content_type_id] == COURSE and row.object_id in by_pk:
            visible.append((row, by_pk[row.object_id], None))
        elif types[row.content_type_id] == LESSON and row.object_id in lessons:
            lesson = lessons[row.object_id]
            visible.append((row, by_path[lesson.path[: -2 * Page.steplen]], lesson))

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
