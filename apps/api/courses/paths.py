"""Public, locale-free paths of course content (research R2). The web adds `/hi`."""

from __future__ import annotations

from typing import Any

from wagtail.models import Page

from cms.paths import source_page


def _slug(page: Page) -> str:
    source = source_page(page) or page
    return str(source.slug)


def is_masterclass(course: Page) -> bool:
    source = source_page(course) or course
    return getattr(source.specific, "format", "") == "masterclass"


def course_path(course: Page) -> str:
    """`/courses/{slug}`, or `/masterclass/{slug}` for masterclasses (004 FR-023)."""
    prefix = "masterclass" if is_masterclass(course) else "courses"
    return f"/{prefix}/{_slug(course)}"


def lesson_path(lesson: Page, course: Page | None = None) -> str:
    from .models import course_of

    course = course or course_of(lesson)
    if course is None:
        return f"/courses/{_slug(lesson)}"
    if is_masterclass(course):
        return course_path(course)  # the masterclass page shows its one lesson
    return f"{course_path(course)}/{_slug(lesson)}"


def subject_path(subject: Any) -> str:
    return f"/subjects/{subject.slug}"


def learning_path_path(path: Any) -> str:
    return f"/paths/{path.slug}"
