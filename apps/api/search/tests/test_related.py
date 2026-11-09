"""US5 (FR-019 to FR-022): related courses, related Questions and answers about a lesson's topic."""

import pytest

from courses.models import RelatedCourse
from courses.tests.factories import course
from qa.tests.factories import question
from search import related
from search.tests.factories import library

pytestmark = pytest.mark.django_db


@pytest.fixture
def lib():
    return library()


def test_fill_keeps_manual_order_then_similar_never_self_or_twice(lib, settings):
    settings.SEARCH = {**settings.SEARCH, "RELATED_MIN": -1.0}  # fake vectors: take any neighbour
    extra = course(
        "Python projects", "python-projects", chapters=1, lessons=1, resource_lesson=False
    )
    algebra, python = lib["algebra"].translation_key, lib["python"].translation_key
    keys = related.fill(
        [extra.translation_key, extra.translation_key, algebra], "course", algebra, 4
    )
    assert keys[0] == extra.translation_key
    assert algebra not in keys and len(keys) == len(set(keys))
    assert python in keys  # filled by similarity
    assert len(related.fill([], "course", algebra, 1)) == 1


def test_unpublished_courses_are_never_related(lib, settings):
    settings.SEARCH = {**settings.SEARCH, "RELATED_MIN": -1.0}
    lib["python"].unpublish()
    keys = related.fill([], "course", lib["algebra"].translation_key, 4)
    assert lib["python"].translation_key not in keys


def test_course_payload_manual_first(anon, lib, settings):
    settings.SEARCH = {**settings.SEARCH, "RELATED_MIN": -1.0}
    page = lib["algebra"]
    RelatedCourse.objects.create(page=page, course=lib["python"], sort_order=0)
    body = anon.get(f"/api/v1/courses/{page.slug}/").json()
    assert body["related"][0]["slug"] == "python-for-beginners"
    assert page.slug not in [card["slug"] for card in body["related"]]
    assert len(body["related"]) <= 4


def test_lesson_lists_close_questions_only(anon, lib, settings):
    loops = lib["loops"]
    question(
        "How do loops repeat code in Python?",
        "loops-question",
        question="for loops and while loops",
    )
    settings.SEARCH = {**settings.SEARCH, "LESSON_QA_MIN": 0.3}
    body = anon.get("/api/v1/courses/python-for-beginners/lessons/loops/").json()
    titles = [q["title"] for q in body["lesson"]["related_questions"]]
    assert "How do loops repeat code in Python?" in titles and len(titles) <= 3
    settings.SEARCH = {**settings.SEARCH, "LESSON_QA_MIN": 0.999}
    body = anon.get("/api/v1/courses/python-for-beginners/lessons/loops/").json()
    assert body["lesson"]["related_questions"] == []
    assert loops.slug == "loops"
