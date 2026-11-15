"""Which public courses a staff member's reports cover (docs/04: Instructor "own courses")."""

from __future__ import annotations

from typing import Any

from django.db.models import QuerySet

from courses.models import CourseInstructor, CoursePage
from courses.public import public_courses

from .models import VIEW_COURSE_ANALYTICS, VIEW_KPIS


def sees_all_courses(user: Any) -> bool:
    """Super Admin and Admin: the roles that also see the site-wide numbers."""
    return bool(user.is_active and user.has_perm(VIEW_KPIS))


def courses_for(user: Any) -> QuerySet[CoursePage]:
    """All public courses for Admins; an Instructor's own; none without the report permission."""
    if not (user.is_active and user.has_perm(VIEW_COURSE_ANALYTICS)):
        return CoursePage.objects.none()
    courses = public_courses()
    if sees_all_courses(user):
        return courses
    own = CourseInstructor.objects.filter(instructor__user=user).values("page_id")
    return courses.filter(pk__in=own)


def scope_key(user: Any) -> str:
    """Cache key part: one shared entry for everyone who sees all courses, one per Instructor."""
    return "all" if sees_all_courses(user) else f"u{user.pk}"
