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


@pytest.fixture
def quiet(monkeypatch):
    """No automatic embedding after indexing (edits skip publish signals): pending stays visible."""
    monkeypatch.setattr(indexing, "on_pending", None)


def retitle(page, title):
    type(page).objects.filter(pk=page.pk).update(title=title)  # no publish: no signal


def test_text_change_makes_embedding_pending_only_when_text_changes(lib, quiet):
    loops = lib["loops"]
    indexing.index_item("lesson", loops.translation_key)
    assert indexing.status()["lesson"]["pending"] == 0
    retitle(loops, "Loops and iteration in Python")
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


def test_unpublishing_removes_at_once_and_rebuild_drops_stale_rows(lib):
    key = lib["velocity"].translation_key
    stale = list(SearchDocument.objects.filter(key=key))
    lib["velocity"].unpublish()  # the signal removes it
    assert not SearchDocument.objects.filter(key=key).exists()
    SearchDocument.objects.bulk_create(stale)  # as a missed signal would leave it
    result = indexing.rebuild("question")
    assert result.removed == 1
    assert not SearchDocument.objects.filter(key=key).exists()


def test_failed_embeddings_are_counted_and_given_up_after_three(lib, monkeypatch, quiet):
    from search import embedder

    retitle(lib["loops"], "Loops, again")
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


def test_a_vanished_translation_never_takes_the_english_rows_with_it(lib, quiet):
    from courses.tests.factories import translate_course

    hindi = translate_course(lib["algebra"])
    key = lib["algebra"].translation_key
    indexing.index_item("course", key)
    SearchEmbedding.objects.filter(key=key, locale="hi").delete()  # its embedding is pending
    type(hindi).objects.filter(pk=hindi.pk).update(live=False)  # unpublished without a signal
    indexing.embed_pending()
    assert set(SearchDocument.objects.filter(key=key).values_list("locale", flat=True)) == {"en"}
    assert SearchEmbedding.objects.filter(key=key, locale="en").exists()
