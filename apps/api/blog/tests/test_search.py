"""Articles in global search (T037): kind `article`, live articles only, every language version."""

import pytest
from django.core.cache import cache

from blog.tests.factories import article, blog_index, translate
from search import engine, indexing
from search.documents import public_keys, versions
from search.models import SearchDocument
from search.results import rows

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _fake_embedder(settings):
    settings.SEARCH = {**settings.SEARCH, "EMBEDDER": "fake", "ON_COMMIT": False}
    cache.clear()
    yield
    cache.clear()


def found(text: str) -> list:
    return engine.search(text, use_semantic=False).keys("article")


def page_keys() -> set:
    return set(public_keys("article"))


def test_a_live_article_is_indexed_in_each_language(pages):
    page = article("Photosynthesis explained", "photosynthesis-explained", tags=("revision",))
    translate(page, title="प्रकाश संश्लेषण")
    parts = {v.locale: v for v in versions("article", page.translation_key)}
    assert set(parts) == {"en", "hi"}
    assert parts["en"].a == "Photosynthesis explained"
    assert "Study tips" in parts["en"].c and "Revision" in parts["en"].c
    assert parts["hi"].a == "प्रकाश संश्लेषण"
    assert found("photosynthesis") == [page.translation_key]
    assert found("प्रकाश") == [page.translation_key]


def test_drafts_and_scheduled_articles_are_not_found(pages):
    draft = article("Photosynthesis draft", "photosynthesis-draft", publish=False)
    assert page_keys() == set()
    assert indexing.index_item("article", draft.translation_key) is False
    assert found("photosynthesis") == []


def test_unpublishing_removes_the_article(pages):
    page = article("Photosynthesis explained", "photosynthesis-explained")
    assert found("photosynthesis") == [page.translation_key]
    page.unpublish()
    assert found("photosynthesis") == []
    assert not SearchDocument.objects.filter(kind="article", key=page.translation_key).exists()


def test_a_draft_blog_hides_every_article(pages):
    page = article("Photosynthesis explained", "photosynthesis-explained")
    blog_index("en").unpublish()
    assert page.translation_key not in page_keys()
    assert found("photosynthesis") == []


def test_rows_use_the_readers_language_or_the_original_with_a_badge(pages):
    page = article("केवल हिंदी लेख", "hindi-only", language="hi")
    (row,) = rows("article", [page.translation_key], "en")
    assert row["title"] == "केवल हिंदी लेख" and row["path"] == "/blog/hindi-only"
    assert row["fallback"] is True and row["context"] == "Study tips"
    (row,) = rows("article", [page.translation_key], "hi")
    assert row["fallback"] is False


def test_preview_has_an_article_group(pages, client):
    article("Photosynthesis explained", "photosynthesis-explained")
    data = client.get("/api/v1/search/", {"q": "photosynthesis"}).json()
    group = next(g for g in data["groups"] if g["kind"] == "article")
    assert group["total"] == 1 and group["results"][0]["kind"] == "article"
    page = client.get("/api/v1/search/article/", {"q": "photosynthesis"}).json()
    assert page["kind"] == "article" and len(page["results"]) == 1
