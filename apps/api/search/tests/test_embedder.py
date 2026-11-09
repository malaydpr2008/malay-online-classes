import time

import numpy as np
import pytest
from django.core.cache import cache

from search import embedder


def test_fake_vectors_are_normalised_and_stable():
    a = embedder.embed_passages(["loops in python", "loops in python"])
    assert a.shape == (2, embedder.DIM)
    assert np.allclose(np.linalg.norm(a, axis=1), 1.0)
    assert np.allclose(a[0], a[1])


def test_fake_texts_sharing_words_are_more_similar():
    q = np.array(embedder.embed_query("python loops", use_cache=False))
    near, far = embedder.embed_passages(["Loops in Python", "Cooking rice"])
    assert float(q @ near) > float(q @ far)


def test_off_returns_no_vector(settings):
    settings.SEARCH = {**settings.SEARCH, "EMBEDDER": "off"}
    assert embedder.embed_query("algebra") is None
    assert embedder.model_id() is None


def test_query_vector_is_cached_by_hash_without_the_text():
    embedder.embed_query("  Algebra   BASICS ")
    keys = list(cache._cache.keys())  # type: ignore[attr-defined]  # locmem in tests
    assert len(keys) == 1
    assert "algebra" not in keys[0].lower()
    assert embedder.embed_query("algebra basics") is not None


def test_over_budget_returns_none(monkeypatch):
    def slow(text):
        time.sleep(0.3)
        return [0.0] * embedder.DIM

    monkeypatch.setattr(embedder, "_compute_query", slow)
    assert embedder.embed_query("slow query", budget_ms=20) is None


def test_failure_returns_none(monkeypatch):
    def boom(text):
        raise RuntimeError("model broken")

    monkeypatch.setattr(embedder, "_compute_query", boom)
    assert embedder.embed_query("anything", use_cache=False) is None


def test_onnx_loads_only_from_model_dir(settings, tmp_path):
    settings.SEARCH = {**settings.SEARCH, "EMBEDDER": "onnx", "MODEL_DIR": str(tmp_path)}
    with pytest.raises(FileNotFoundError):
        embedder.get_backend()
    assert embedder.model_id() is None  # logged, not raised, for callers
