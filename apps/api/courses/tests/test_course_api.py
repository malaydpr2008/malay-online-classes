"""Course landing API (US1, US2-1/2/6/7, FR-016, FR-017)."""

import pytest
from django.test import Client

from courses.models import ChapterPage, CourseResource, LessonPage, RelatedCourse

from .factories import course, make_document, site, translate_course

pytestmark = pytest.mark.django_db


def get(slug, locale="en"):
    return Client().get(f"/api/v1/courses/{slug}/", {"locale": locale})


def test_course_landing_shape():
    site()
    page = course(faq=[{"type": "item", "value": {"question": "Free?", "answer": "<p>Yes</p>"}}])
    CourseResource.objects.create(page=page, document=make_document("Formula sheet"))
    response = get("algebra-basics")
    assert response.status_code == 200
    assert response["Cache-Control"] == "public, max-age=60"
    data = response.json()
    assert data["title"] == "Algebra basics" and data["format"] == "text"
    assert data["path"] == "/courses/algebra-basics"
    assert data["lesson_count"] == 7 and data["total_minutes"] == 23
    assert data["subject"]["slug"] == "mathematics"
    assert data["instructors"] == ["Asha Verma"]
    assert data["instructors_full"][0]["bio"] == "Teaches maths."
    assert data["tags"] == [{"slug": "board-exam", "name": "Board exam"}]
    assert len(data["outcomes"]) == 4
    assert [c["slug"] for c in data["chapters"]] == ["chapter-1", "chapter-2", "chapter-3"]
    assert [item["slug"] for item in data["chapters"][2]["lessons"]] == [
        "lesson-3-1",
        "lesson-3-2",
        "worksheet",
    ]
    assert data["chapters"][0]["lessons"][0]["path"] == "/courses/algebra-basics/lesson-1-1"
    assert data["first_lesson"]["slug"] == "lesson-1-1"
    assert data["faq"] == [{"question": "Free?", "answer_html": "<p>Yes</p>"}]
    resource = data["resources"][0]
    assert resource["title"] == "Formula sheet" and resource["extension"] == "pdf"
    assert resource["url"].startswith("/api/v1/documents/")
    assert data["cover"]["sources"][0]["type"] == "image/avif"
    assert data["fallback"] is False
    assert data["translations"] == [{"locale": "en", "path": "/courses/algebra-basics"}]


def test_draft_chapters_and_lessons_are_hidden():
    site()
    course(chapters=2, lessons=2, resource_lesson=False)
    LessonPage.objects.get(slug="lesson-1-2").unpublish()
    ChapterPage.objects.get(slug="chapter-2").unpublish()
    data = get("algebra-basics").json()
    assert [c["slug"] for c in data["chapters"]] == ["chapter-1"]
    assert [item["slug"] for item in data["chapters"][0]["lessons"]] == ["lesson-1-1"]
    assert data["lesson_count"] == 1


@pytest.mark.parametrize("state", ["draft", "unpublished", "empty", "missing"])
def test_non_public_course_is_404(state):
    site()
    if state == "draft":
        course(publish=False)
    elif state == "unpublished":
        course().unpublish()
    elif state == "empty":
        course(chapters=0, resource_lesson=False)
    response = get("algebra-basics")
    assert response.status_code == 404


def test_hindi_course_and_fallback():
    site()
    page = course()
    assert get("algebra-basics", "hi").json()["fallback"] is True
    translate_course(page)
    data = get("algebra-basics", "hi").json()
    assert data["fallback"] is False and data["content_locale"] == "hi"
    assert data["title"] == "बीजगणित की बुनियाद"
    assert data["chapters"][0]["title"] == "अध्याय 1"
    assert data["chapters"][0]["lessons"][0]["title"] == "पाठ 1.1"
    # structure and slugs stay English (research R2, R3)
    assert data["slug"] == "algebra-basics" and data["subject"]["slug"] == "mathematics"
    assert {t["locale"] for t in data["translations"]} == {"en", "hi"}


def test_related_courses_only_public():
    site()
    page = course()
    other = course("Geometry", "geometry")
    hidden = course("Hidden", "hidden", publish=False)
    RelatedCourse.objects.create(page=page, course=other, sort_order=0)
    RelatedCourse.objects.create(page=page, course=hidden, sort_order=1)
    assert [c["slug"] for c in get("algebra-basics").json()["related"]] == ["geometry"]


def test_course_paths_lists_public_courses_and_lessons():
    site()
    course(chapters=1, lessons=2, resource_lesson=False)
    course("Hidden", "hidden", publish=False)
    data = Client().get("/api/v1/courses/paths/").json()
    assert [(d["course"], d["lessons"]) for d in data] == [
        ("algebra-basics", ["lesson-1-1", "lesson-1-2"])
    ]
