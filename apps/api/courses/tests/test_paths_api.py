"""Learning paths API (US4, FR-014, FR-015)."""

import pytest
from django.test import Client
from wagtail.models import Locale

from courses.models import LearningPath, PathItem

from .factories import course, site

pytestmark = pytest.mark.django_db


def make_path(courses, *, live=True, slug="class-10-maths", notes=None):
    path = LearningPath(
        title="Class 10 Maths", slug=slug, locale=Locale.objects.get(language_code="en")
    )
    notes = notes or [""] * len(courses)
    path.items = [
        PathItem(course=c, note=n, locale=path.locale) for c, n in zip(courses, notes, strict=True)
    ]
    path.save()
    if live:
        path.save_revision().publish()
    else:
        path.live = False
        path.save()
    return path


def get(url, locale="en"):
    return Client().get(url, {"locale": locale})


def test_path_detail_in_order_with_notes_and_hours():
    site()
    a = course("A", "a", chapters=1, lessons=1, resource_lesson=False, words_per_lesson=6000)
    b = course("B", "b", chapters=1, lessons=1, resource_lesson=False, words_per_lesson=6000)
    make_path([b, a], notes=["", "Do this after B"])
    data = get("/api/v1/learning-paths/class-10-maths/").json()
    assert [step["course"]["slug"] for step in data["items"]] == ["b", "a"]
    assert data["items"][1]["note"] == "Do this after B"
    assert data["course_count"] == 2
    assert data["total_minutes"] == 62  # two courses of 31 min
    assert data["estimated_hours"] == 1.0
    assert data["path"] == "/paths/class-10-maths"


def test_non_public_courses_are_skipped_and_not_counted():
    site()
    a = course("A", "a", chapters=1, lessons=1, resource_lesson=False)
    hidden = course("Hidden", "hidden", publish=False)
    make_path([a, hidden])
    data = get("/api/v1/learning-paths/class-10-maths/").json()
    assert [step["course"]["slug"] for step in data["items"]] == ["a"]
    assert data["course_count"] == 1


def test_draft_paths_are_hidden_and_list_is_ordered():
    site()
    a = course("A", "a", chapters=1, lessons=1, resource_lesson=False)
    make_path([a], live=False, slug="draft")
    make_path([a], slug="live")
    assert get("/api/v1/learning-paths/draft/").status_code == 404
    assert [p["slug"] for p in get("/api/v1/learning-paths/").json()] == ["live"]


def test_course_landing_lists_its_paths():
    site()
    a = course("A", "a", chapters=1, lessons=1, resource_lesson=False)
    make_path([a])
    data = get("/api/v1/courses/a/").json()
    assert [p["slug"] for p in data["paths"]] == ["class-10-maths"]
