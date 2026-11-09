import pytest

from search import embedder, engine, indexing, semantic
from search.models import SearchDocument
from search.tests.factories import library

pytestmark = pytest.mark.django_db


@pytest.fixture
def lib():
    return library()


def test_fuse_prefers_items_in_both_lists():
    from uuid import uuid4

    a, b, c = uuid4(), uuid4(), uuid4()
    assert engine.fuse([a, b], [c, b])[0] == b


def test_search_groups_by_kind(lib):
    outcome = engine.search("loops python")
    assert outcome.semantic is True
    assert outcome.keys("lesson")[0] == lib["loops"].translation_key
    assert lib["python"].translation_key in outcome.keys("course")


def test_semantic_off_still_returns_word_results(lib, settings):
    settings.SEARCH = {**settings.SEARCH, "EMBEDDER": "off"}
    outcome = engine.search("quadratic")
    assert outcome.semantic is False
    assert outcome.keys("lesson")[0] == lib["quadratic"].translation_key


def test_budget_timeout_falls_back_to_words(lib, monkeypatch):
    monkeypatch.setattr(embedder, "embed_query", lambda *a, **k: None)
    outcome = engine.search("loops")
    assert outcome.semantic is False
    assert lib["loops"].translation_key in outcome.keys("lesson")


def test_meaning_match_without_shared_title_words(lib, monkeypatch):
    """A semantic hit alone is enough to appear (fake vectors share the word 'repeat')."""
    outcome = engine.search("repeat code")
    assert lib["loops"].translation_key in outcome.keys("lesson")


def test_one_result_per_item_across_languages(lib):
    from courses.tests.factories import translate_course

    translate_course(lib["algebra"])
    indexing.index_item("course", lib["algebra"].translation_key)
    assert SearchDocument.objects.filter(key=lib["algebra"].translation_key).count() == 2
    keys = engine.search("algebra").keys("course")
    assert keys.count(lib["algebra"].translation_key) == 1


def test_stale_row_never_leaks(lib):
    """Unpublishing without re-indexing (e.g. a missed signal) must not show the item."""
    from search.models import SearchEmbedding

    key = lib["loops"].translation_key
    docs = list(SearchDocument.objects.filter(key=key))
    vectors = list(SearchEmbedding.objects.filter(key=key))
    lib["loops"].unpublish()
    # leave the rows as a missed signal would (signals may already have removed them)
    SearchDocument.objects.filter(key=key).delete()
    SearchEmbedding.objects.filter(key=key).delete()
    SearchDocument.objects.bulk_create(docs)
    SearchEmbedding.objects.bulk_create(vectors)
    assert lib["loops"].translation_key not in engine.search("loops").keys("lesson")


def test_semantic_threshold_filters(lib):
    vector = embedder.embed_query("zzz unrelated words", use_cache=False)
    assert vector is not None
    found = semantic.nearest_to_vector(vector, ["lesson"], min_similarity=0.99, limit=5)
    assert found["lesson"] == []
