import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from courses.tests.factories import translate_course
from search import indexing
from search.tests.factories import library

pytestmark = pytest.mark.django_db


@pytest.fixture
def lib():
    return library()


def test_preview_groups_in_fixed_order(anon, lib):
    response = anon.get("/api/v1/search/", {"q": "loops"})
    assert response.status_code == 200
    body = response.json()
    kinds = [g["kind"] for g in body["groups"]]
    assert kinds == ["course", "lesson", "question", "path", "article"]
    lessons = body["groups"][1]
    assert lessons["results"][0]["title"] == "Loops in Python"
    row = lessons["results"][0]
    assert row["path"] == "/courses/python-for-beginners/loops"
    assert row["context"] == "Python for beginners"
    assert row["fallback"] is False
    assert body["semantic"] is True
    assert response["Cache-Control"] == "public, max-age=60"
    assert not response.cookies


def test_preview_caps_each_group(anon, lib, settings):
    settings.SEARCH = {**settings.SEARCH, "PREVIEW_PER_KIND": 1}
    body = anon.get("/api/v1/search/", {"q": "equations"}).json()
    lessons = body["groups"][1]
    assert lessons["total"] >= 2 and len(lessons["results"]) == 1


def test_paged_kind(anon, lib, settings):
    settings.SEARCH = {**settings.SEARCH, "PAGE_SIZE": 1}
    first = anon.get("/api/v1/search/lesson/", {"q": "equations"}).json()
    assert first["kind"] == "lesson" and len(first["results"]) == 1 and first["next"] == 2
    second = anon.get("/api/v1/search/lesson/", {"q": "equations", "page": 2}).json()
    assert second["results"][0]["key"] != first["results"][0]["key"]
    assert anon.get("/api/v1/search/nonsense/", {"q": "equations"}).status_code == 404


def test_hindi_reader_gets_hindi_titles_and_english_fallback(anon, lib):
    translate_course(lib["algebra"])
    indexing.index_item("course", lib["algebra"].translation_key)
    body = anon.get("/api/v1/search/course/", {"q": "algebra", "locale": "hi"}).json()
    algebra = next(r for r in body["results"] if r["key"] == str(lib["algebra"].translation_key))
    assert algebra["title"] == "बीजगणित की बुनियाद" and algebra["fallback"] is False
    body = anon.get("/api/v1/search/course/", {"q": "python", "locale": "hi"}).json()
    assert body["results"][0]["fallback"] is True


def test_too_short_and_punctuation(anon, lib):
    response = anon.get("/api/v1/search/", {"q": " a "})
    assert response.status_code == 400 and response.json() == {"code": "query_too_short"}
    body = anon.get("/api/v1/search/", {"q": "?!…"}).json()
    assert all(g["results"] == [] for g in body["groups"])
    assert anon.get("/api/v1/search/", {"q": "x" * 900}).status_code == 200


def test_throttled(anon, lib, settings):
    rates = settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]
    settings.REST_FRAMEWORK = {
        **settings.REST_FRAMEWORK,
        "DEFAULT_THROTTLE_RATES": {**rates, "search": "2/min"},
    }
    from rest_framework.throttling import ScopedRateThrottle

    ScopedRateThrottle.THROTTLE_RATES = settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]
    try:
        codes = [anon.get("/api/v1/search/", {"q": "loops"}).status_code for _ in range(3)]
    finally:
        ScopedRateThrottle.THROTTLE_RATES = rates
    assert codes == [200, 200, 429]


def test_query_count_is_bounded(anon, lib):
    with CaptureQueriesContext(connection) as ctx:
        anon.get("/api/v1/search/", {"q": "equations python"})
    assert len(ctx.captured_queries) <= 40, len(ctx.captured_queries)


def test_rows_are_cached_and_forgotten_when_the_item_changes(anon, lib):
    first = anon.get("/api/v1/search/lesson/", {"q": "loops"}).json()["results"][0]
    assert first["title"] == "Loops in Python"
    with CaptureQueriesContext(connection) as warm:
        anon.get("/api/v1/search/lesson/", {"q": "loops"})
    loops = lib["loops"]
    loops.title = "Loops, while and for"
    loops.save_revision().publish()  # the publish signal re-indexes and forgets the cached row
    again = anon.get("/api/v1/search/lesson/", {"q": "loops"}).json()["results"][0]
    assert again["title"] == "Loops, while and for"
    assert len(warm.captured_queries) < 40
