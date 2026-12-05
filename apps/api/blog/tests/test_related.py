"""Related articles (T038): same category and shared tags first, then meaning; never itself."""

import pytest
from django.core.cache import cache

from blog import public
from blog.tests.factories import article, category, translate

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _fake_embedder(settings):
    settings.SEARCH = {**settings.SEARCH, "EMBEDDER": "fake", "ON_COMMIT": False}
    cache.clear()


def slugs(page, language="en"):
    return [row.slug for row in public.related(page, language)]


def test_same_category_and_shared_tags_come_first(pages):
    other = category("Science", "science")
    page = article("Fractions", "fractions", tags=("basics", "ncert"))
    article("Two tags", "two-tags", category=other, tags=("basics", "ncert"))
    article("One tag", "one-tag", category=other, tags=("basics",))
    article("Same category", "same-category")
    article("Unrelated", "unrelated", category=other, tags=("drawing",))
    assert slugs(page)[:3] == ["same-category", "two-tags", "one-tag"]


def test_never_itself_and_never_a_draft(pages):
    page = article("Fractions", "fractions", tags=("basics",))
    article("Draft", "draft-one", tags=("basics",), publish=False)
    assert "fractions" not in slugs(page) and "draft-one" not in slugs(page)


def test_rows_follow_the_readers_language(pages):
    page = article("Fractions", "fractions", tags=("basics",))
    both = article("Decimals", "decimals", tags=("basics",))
    translate(both, title="दशमलव")
    (row,) = [r for r in public.related(page, "hi") if r.translation_key == both.translation_key]
    assert row.title == "दशमलव" and row.fallback is False


def test_the_article_payload_has_three_related_cards(pages, anon):
    page = article("Fractions", "fractions", tags=("basics",))
    for n in range(5):
        article(f"Neighbour {n}", f"neighbour-{n}", tags=("basics",))
    data = anon.get(f"/api/v1/blog/articles/{page.slug}/").json()
    assert len(data["related"]) == 3
    assert all(card["slug"] != "fractions" for card in data["related"])
