"""Catalog API (US3, FR-018, FR-019, SC-003, research R5)."""

import pytest
from django.test import Client

from courses.models import Subject

from .factories import course, site, subject, translate_course

pytestmark = pytest.mark.django_db
URL = "/api/v1/courses/"


def get(query="", locale="en"):
    sep = "&" if query else ""
    return Client().get(f"{URL}?locale={locale}{sep}{query}")


def slugs(data):
    return [card["slug"] for card in data["results"]]


@pytest.fixture
def catalog():
    site()
    computer = subject("Computer", "computer")

    course("algebra", "algebra", format="text", level="beginner", featured=True, sort_priority=5)
    course("geometry", "geometry", format="series", level="advanced", content_language="hi")
    course(
        "python",
        "python",
        subject=computer,
        format="series",
        level="beginner",
        chapters=4,
        lessons=5,
        words_per_lesson=3000,  # 20 lessons of 15 min = 5 h, plus the worksheet: over 5 h
    )
    course("hidden", "hidden", publish=False)
    return computer


def test_no_filters_lists_public_courses_recommended_first(catalog):
    data = get().json()
    assert data["count"] == 3
    assert slugs(data)[0] == "algebra"  # featured first
    assert "hidden" not in slugs(data)
    assert data["next_page"] is None and data["page"] == 1
    assert data["applied"]["sort"] == "recommended"


def test_or_within_facet_and_across_facets(catalog):
    assert sorted(slugs(get("format=text&format=series").json())) == [
        "algebra",
        "geometry",
        "python",
    ]
    assert slugs(get("format=series&level=beginner").json()) == ["python"]
    assert slugs(get("subject=mathematics&level=advanced").json()) == ["geometry"]
    assert slugs(get("language=hi").json()) == ["geometry"]


def test_duration_buckets(catalog):
    assert sorted(slugs(get("duration=lt1h").json())) == ["algebra", "geometry"]
    assert slugs(get("duration=gt5h").json()) == ["python"]
    assert get("duration=1to5h").json()["count"] == 0


def test_facet_counts_exclude_their_own_facet(catalog):
    data = get("format=series").json()
    formats = {o["value"]: o["count"] for o in data["facets"]["format"]}
    assert formats == {"series": 2, "text": 1}  # other formats still counted
    subjects = {o["value"]: o["count"] for o in data["facets"]["subject"]}
    assert subjects == {"mathematics": 1, "computer": 1}  # filtered by format
    levels = {o["value"]: o["count"] for o in data["facets"]["level"]}
    assert levels == {"beginner": 1, "advanced": 1}


def test_sorts_are_stable(catalog):
    assert slugs(get("sort=shortest").json())[-1] == "python"
    newest = slugs(get("sort=newest").json())
    assert newest[0] == "python" and set(newest) == {"algebra", "geometry", "python"}


def test_unknown_values_and_parameters_are_ignored(catalog):
    data = get("format=video&subject=nope&level=beginner&sort=weird&page=abc&foo=1").json()
    assert data["applied"]["format"] == [] and data["applied"]["subject"] == []
    assert data["applied"]["level"] == ["beginner"]
    assert data["applied"]["sort"] == "recommended" and data["page"] == 1
    assert sorted(slugs(data)) == ["algebra", "python"]


def test_archived_subject_is_not_a_filter_or_facet(catalog):
    catalog.is_archived = True
    catalog.save()
    data = get("subject=computer").json()
    assert data["applied"]["subject"] == []
    assert [o["value"] for o in data["facets"]["subject"]] == ["mathematics"]


def test_paging_and_through_page():
    site()
    for n in range(26):
        course(f"Course {n:02}", f"course-{n:02}", chapters=1, lessons=1, resource_lesson=False)
    first = get("sort=newest").json()
    assert first["count"] == 26 and len(first["results"]) == 24 and first["next_page"] == 2
    second = get("sort=newest&page=2").json()
    assert len(second["results"]) == 2 and second["next_page"] is None
    assert not set(slugs(first)) & set(slugs(second))
    both = get("sort=newest&page=2&through_page=true").json()
    assert slugs(both) == slugs(first) + slugs(second)


def test_hindi_returns_the_same_set_in_hindi(catalog):
    from courses.models import CoursePage

    translate_course(CoursePage.objects.get(slug="algebra", locale__language_code="en"), "बीजगणित")
    en = get("subject=mathematics").json()
    hi = get("subject=mathematics", "hi").json()
    assert slugs(en) == slugs(hi)
    algebra = next(card for card in hi["results"] if card["slug"] == "algebra")
    assert algebra["title"] == "बीजगणित" and algebra["fallback"] is False
    geometry = next(card for card in hi["results"] if card["slug"] == "geometry")
    assert geometry["fallback"] is True


def test_rows_and_subjects(catalog):
    rows = Client().get("/api/v1/courses/rows/").json()
    assert [c["slug"] for c in rows["featured"]] == ["algebra"]
    # subjects by sort order, then name
    assert [(r["subject"]["slug"], r["total"]) for r in rows["subjects"]] == [
        ("computer", 1),
        ("mathematics", 2),
    ]
    subjects = Client().get("/api/v1/subjects/").json()
    assert {s["slug"]: s["course_count"] for s in subjects} == {"mathematics": 2, "computer": 1}
    detail = Client().get("/api/v1/subjects/mathematics/", {"locale": "hi"}).json()
    assert detail["fallback"] is True and detail["intro"] == []
    assert Client().get("/api/v1/subjects/nope/").status_code == 404
    Subject.objects.filter(slug="computer").update(is_archived=True)
    assert Client().get("/api/v1/subjects/computer/").status_code == 404
