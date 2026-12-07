"""Course admin: a "Courses" menu for taxonomy and paths; a warning on non-public courses."""

from __future__ import annotations

from typing import Any

from django.contrib import messages
from django.http import HttpRequest
from wagtail import hooks
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet, SnippetViewSetGroup

from workspace import quick_actions

from .models import CoursePage, CoursesIndexPage, Instructor, LearningPath, Subject, Tag


class SubjectViewSet(SnippetViewSet):
    model = Subject
    icon = "folder-open-inverse"
    list_display = ["name", "slug", "is_archived", "locale"]
    search_fields = ["name", "slug"]
    search_backend_name = None  # a plain database filter: the model is not in the search index
    menu_label = "Subjects"


class TagViewSet(SnippetViewSet):
    model = Tag
    icon = "tag"
    list_display = ["name", "slug", "locale"]
    search_fields = ["name", "slug"]
    search_backend_name = None  # a plain database filter: the model is not in the search index
    menu_label = "Tags"


class InstructorViewSet(SnippetViewSet):
    model = Instructor
    icon = "user"
    list_display = ["name", "title", "locale"]
    search_fields = ["name", "title"]
    search_backend_name = None  # a plain database filter: the model is not in the search index
    menu_label = "Instructors"


class LearningPathViewSet(SnippetViewSet):
    model = LearningPath
    icon = "list-ol"
    list_display = ["title", "level", "featured", "locale"]
    search_fields = ["title"]
    search_backend_name = None  # a plain database filter: the model is not in the search index
    menu_label = "Learning paths"


class CourseSnippets(SnippetViewSetGroup):
    menu_label = "Course setup"
    menu_icon = "folder-inverse"
    menu_order = 250
    items = (SubjectViewSet, TagViewSet, InstructorViewSet, LearningPathViewSet)


register_snippet(CourseSnippets)


@hooks.register("before_edit_page")
def warn_when_course_is_not_public(request: HttpRequest, page: Any) -> None:
    """FR-010: a live course without a published lesson is hidden from Visitors."""
    specific = page.specific
    if (
        request.method == "GET"
        and isinstance(specific, CoursePage)
        and specific.live
        and specific.lesson_count == 0
    ):
        messages.warning(
            request,
            "This course is not visible on the website yet: publish at least one chapter "
            "and one lesson in it.",
        )


# ── Dashboard quick action (slice 018c US4): a course under the English courses section ───────


def _new_course_url(request: Any) -> str | None:
    from django.urls import reverse

    index = CoursesIndexPage.objects.filter(locale__language_code="en").first()
    if index is None or not index.permissions_for_user(request.user).can_add_subpage():
        return None
    return reverse("wagtailadmin_pages:add", args=["courses", "coursepage", index.pk])


quick_actions.register(
    key="course", label="New course", icon="list-ul", order=30, url=_new_course_url
)
