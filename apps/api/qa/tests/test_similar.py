"""Slice 010 US4 (FR-017, FR-018): similar answered Questions while asking."""

import logging

import pytest
from django.core.cache import cache

from .factories import question

pytestmark = pytest.mark.django_db
URL = "/api/v1/questions/similar/"


@pytest.fixture
def asked(pages):
    return {
        "speed": question(
            "What is the difference between speed and velocity?",
            "speed-velocity",
            question="Speed and velocity explained with a car example.",
        ),
        "fractions": question("How do I add fractions?", "add-fractions"),
        "hidden": question("Speed velocity draft", "draft-speed", publish=False),
    }


def slugs(response):
    return [card["slug"] for card in response.json()["results"]]


def test_paraphrase_is_suggested_public_only(anon, asked, settings):
    settings.SEARCH = {**settings.SEARCH, "SIMILAR_MIN": 0.3}  # fake vectors: shared words only
    response = anon.post(
        URL, {"text": "difference between velocity and speed", "locale": "en"}, format="json"
    )
    assert response.status_code == 200
    assert slugs(response)[0] == "speed-velocity"
    assert "draft-speed" not in slugs(response)
    assert len(slugs(response)) <= 5
    assert response["Cache-Control"] == "no-store"


def test_unrelated_text_gets_nothing(anon, asked):
    response = anon.post(
        URL, {"text": "how to bake a chocolate cake", "locale": "en"}, format="json"
    )
    assert slugs(response) == []


def test_needs_three_words(anon, asked):
    response = anon.post(URL, {"text": "speed velocity"}, format="json")
    assert response.status_code == 400
    assert anon.get(URL).status_code == 405  # a draft never travels in a URL


def test_text_is_not_logged_or_cached(anon, asked, caplog):
    cache.clear()
    secret = "my secret draft about velocity please"
    with caplog.at_level(logging.DEBUG):
        anon.post(URL, {"text": secret, "locale": "en"}, format="json")
    assert "secret draft" not in caplog.text
    assert not any("secret" in str(key) for key in getattr(cache, "_cache", {}))


def test_throttled(anon, asked, settings):
    from rest_framework.throttling import ScopedRateThrottle

    rates = {**settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"], "search_similar": "2/min"}
    original = ScopedRateThrottle.THROTTLE_RATES
    ScopedRateThrottle.THROTTLE_RATES = rates
    try:
        codes = [
            anon.post(URL, {"text": "one two three four"}, format="json").status_code
            for _ in range(3)
        ]
    finally:
        ScopedRateThrottle.THROTTLE_RATES = original
    assert codes == [200, 200, 429]
