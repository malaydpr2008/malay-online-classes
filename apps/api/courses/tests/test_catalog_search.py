"""Catalog search (slice 010 US3, FR-014, FR-015)."""

import pytest
from django.test import Client

from search import indexing

from .factories import course, site, subject

pytestmark = pytest.mark.django_db
URL = "/api/v1/courses/"


@pytest.fixture
def catalog():
    site()
    computer = subject("Computer", "computer")
    course("Algebra basics", "algebra", short_description="Variables and equations", featured=True)
    course(
        "Python for beginners", "python", subject=computer, short_description="Loops and functions"
    )
    course("Python projects", "python-projects", subject=computer, short_description="Build games")
    course("Geometry", "geometry", short_description="Angles and shapes")
    indexing.rebuild()
    indexing.embed_pending()


def get(query):
    response = Client().get(f"{URL}?locale=en&{query}")
    assert response.status_code == 200
    return response.json()


def slugs(data):
    return [card["slug"] for card in data["results"]]


def test_query_restricts_results_and_facets(catalog):
    data = get("q=python")
    assert set(slugs(data)) == {"python", "python-projects"}
    assert data["count"] == 2
    assert data["applied"]["q"] == "python" and data["applied"]["sort"] == "relevance"
    subjects = {f["value"]: f["count"] for f in data["facets"]["subject"]}
    assert subjects.get("computer") == 2 and subjects.get("mathematics", 0) == 0


def test_typo_and_filters_combine(catalog):
    assert slugs(get("q=pyhton&subject=computer"))[:2] != []
    assert slugs(get("q=python&subject=mathematics")) == []


def test_relevance_order_and_explicit_sort(catalog):
    assert slugs(get("q=python beginners"))[0] == "python"
    newest = get("q=python&sort=newest")
    assert newest["applied"]["sort"] == "newest"
    assert set(slugs(newest)) == {"python", "python-projects"}


def test_relevance_without_query_falls_back(catalog):
    data = get("sort=relevance")
    assert data["applied"]["sort"] == "recommended"
    assert slugs(data)[0] == "algebra"  # featured first, as before
    assert data["applied"]["q"] == ""


def test_no_match_is_empty_not_an_error(catalog):
    data = get("q=zzzqqq")
    assert data["count"] == 0 and data["results"] == []
