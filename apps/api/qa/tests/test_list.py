"""US2: browse, filter, sort, search and related questions (FR-006 to FR-008, SC-004)."""

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from courses.tests.factories import subject
from engagement.models import Like
from qa.models import QuestionPage

from .factories import question, translate_question

pytestmark = pytest.mark.django_db
URL = "/api/v1/questions/"


def make(n, **fields):
    page = question(f"Question number {n} about maths", f"question-{n}", **fields)
    QuestionPage.objects.filter(pk=page.pk).update(
        first_published_at=timezone.now() - timedelta(days=100 - n)
    )
    return page


def slugs(response):
    return [card["slug"] for card in response.json()["results"]]


def test_newest_first_12_per_page(pages, anon):
    for n in range(14):
        make(n)
    first = anon.get(URL)
    assert first.json()["count"] == 14 and first.json()["next_page"] == 2
    assert slugs(first)[:2] == ["question-13", "question-12"] and len(slugs(first)) == 12
    second = anon.get(URL, {"page": 2})
    assert slugs(second) == ["question-1", "question-0"] and second.json()["next_page"] is None
    both = anon.get(URL, {"page": 2, "through_page": "true"})
    assert len(slugs(both)) == 14 and both.json()["next_page"] is None
    assert first["Cache-Control"] == "public, max-age=60"


def test_subject_and_tag_filters_with_facets(pages, anon):
    science = subject("Science", "science")
    make(1)
    make(2, subject=science, tags=("ncert",))
    make(3, tags=("board-exam", "ncert"))
    assert slugs(anon.get(URL, {"subject": "science"})) == ["question-2"]
    assert slugs(anon.get(URL, {"tag": "ncert"})) == ["question-3", "question-2"]
    assert slugs(anon.get(URL, {"tag": "board-exam"})) == ["question-3", "question-1"]
    assert slugs(anon.get(URL, {"subject": "nope"})) == []
    facets = anon.get(URL).json()["facets"]
    assert {(f["value"], f["count"]) for f in facets["subjects"]} == {
        ("mathematics", 2),
        ("science", 1),
    }
    assert {(f["value"], f["count"]) for f in facets["tags"]} == {("board-exam", 2), ("ncert", 2)}


def test_most_liked_orders_but_hides_small_counts(pages, anon):
    quiet, popular = make(1), make(2)
    content_type = ContentType.objects.get_for_model(QuestionPage)
    for n in range(3):
        user = get_user_model().objects.create_user(email=f"f{n}@x.com", password="x")
        Like.objects.create(user=user, content_type=content_type, object_id=quiet.pk)
    response = anon.get(URL, {"sort": "liked"})
    assert slugs(response) == ["question-1", "question-2"]
    assert all(card["like_count"] is None for card in response.json()["results"])
    assert popular.pk


def test_search_english_and_hindi(pages, anon):
    fractions = question("How do fractions work in daily life?", "fractions")
    question("Why is the sky blue at noon?", "sky-blue", question="Light scattering, explained.")
    translate_question(fractions, title="भिन्न रोज़मर्रा में कैसे काम करते हैं?")
    assert slugs(anon.get(URL, {"q": "fractions"})) == ["fractions"]
    assert slugs(anon.get(URL, {"q": "scattering"})) == ["sky-blue"]
    assert slugs(anon.get(URL, {"q": "frac"})) == ["fractions"]  # unfinished last word
    assert slugs(anon.get(URL, {"q": "भिन्न", "locale": "hi"})) == ["fractions"]
    hindi = anon.get(URL, {"q": "भिन्न", "locale": "hi"}).json()["results"][0]
    assert hindi["title"].startswith("भिन्न")
    assert slugs(anon.get(URL, {"q": "volcano"})) == []
    assert slugs(anon.get(URL, {"q": "!!! ???"})) == []


def test_title_matches_rank_above_text_matches(pages, anon):
    question("Is zero an even number?", "zero-even", question="Think about parity.")
    question("What is parity in maths?", "parity", question="Even and odd: zero too.")
    assert slugs(anon.get(URL, {"q": "zero"})) == ["zero-even", "parity"]


def test_related_by_tags_then_subject(pages, anon):
    science = subject("Science", "science")
    page = make(1, tags=("board-exam", "ncert"))
    both = make(2, tags=("board-exam", "ncert"), subject=science)
    one = make(3, tags=("board-exam",), subject=science)
    same_subject = make(4, tags=())
    make(5, tags=(), subject=science)  # nothing in common
    related = anon.get(f"{URL}{page.slug}/").json()["related"]
    # the topic rule first, in order; slice 010 fills the last place with the most similar Question
    assert [card["slug"] for card in related][:3] == [both.slug, one.slug, same_subject.slug]
    assert page.slug not in [card["slug"] for card in related] and len(related) <= 4


def test_bounded_queries(pages, anon):
    for n in range(12):
        make(n)
    anon.get(URL)  # warm the threshold and content type caches
    with CaptureQueriesContext(connection) as few:
        anon.get(URL)
    for n in range(12, 24):
        make(n)
    with CaptureQueriesContext(connection) as many:
        anon.get(URL)
    assert len(many) == len(few)


def test_search_tolerates_typos_within_chips(pages, anon):
    science = subject("Science", "science")
    question("How do fractions work in daily life?", "fractions")
    question("Fractions in chemistry ratios", "chem-fractions", subject=science)
    assert slugs(anon.get(URL, {"q": "fractoins"})) != []  # slice 010: one swapped pair
    assert slugs(anon.get(URL, {"q": "fractions", "subject": "science"})) == ["chem-fractions"]
