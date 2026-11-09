import pytest

from search import indexing
from search.models import SearchDocument, SearchEmbedding, SearchTerm
from search.tests.factories import library

pytestmark = pytest.mark.django_db


@pytest.fixture
def lib():
    return library()


def test_rebuild_indexes_public_items_with_embeddings(lib):
    counts = indexing.status()
    assert counts["course"]["documents"] == 2
    assert counts["lesson"]["documents"] == 3
    assert counts["question"]["documents"] == 2
    assert all(row["pending"] == 0 for row in counts.values())
    assert SearchTerm.objects.filter(word="quadratic").exists()


def test_text_change_makes_embedding_pending_only_when_text_changes(lib):
    loops = lib["loops"]
    indexing.index_item("lesson", loops.translation_key)
    assert indexing.status()["lesson"]["pending"] == 0
    loops.title = "Loops and iteration in Python"
    loops.save_revision().publish()
    indexing.index_item("lesson", loops.translation_key)
    assert indexing.status()["lesson"]["pending"] == 1
    assert indexing.embed_pending() == 1
    assert indexing.status()["lesson"]["pending"] == 0


def test_model_change_makes_everything_pending(lib, monkeypatch):
    from search import embedder

    monkeypatch.setattr(embedder.FakeBackend, "model_id", "fake-v2")
    total = SearchDocument.objects.count()
    assert sum(row["pending"] for row in indexing.status().values()) == total


def test_unpublished_item_leaves_index(lib):
    lib["loops"].unpublish()
    assert indexing.index_item("lesson", lib["loops"].translation_key) is False
    assert not SearchDocument.objects.filter(key=lib["loops"].translation_key).exists()
    assert not SearchEmbedding.objects.filter(key=lib["loops"].translation_key).exists()


def test_rebuild_removes_items_no_longer_public(lib):
    lib["velocity"].unpublish()
    result = indexing.rebuild("question")
    assert result.removed == 1
    assert not SearchDocument.objects.filter(key=lib["velocity"].translation_key).exists()


def test_failed_embeddings_are_counted_and_given_up_after_three(lib, monkeypatch):
    from search import embedder

    lib["loops"].title = "Loops, again"
    lib["loops"].save_revision().publish()
    indexing.index_item("lesson", lib["loops"].translation_key)

    def boom(texts):
        raise RuntimeError("model broken")

    monkeypatch.setattr(embedder, "embed_passages", boom)
    for _ in range(3):
        indexing.embed_pending()
    row = indexing.status()["lesson"]
    assert row["failed"] == 1 and row["pending"] == 0


def test_prune_drops_unused_words(lib):
    SearchTerm.objects.create(word="zebraword", locale="en")
    assert indexing.prune() >= 1
    assert not SearchTerm.objects.filter(word="zebraword").exists()
    assert SearchTerm.objects.filter(word="quadratic").exists()
