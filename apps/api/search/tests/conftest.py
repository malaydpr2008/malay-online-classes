import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from search import embedder


@pytest.fixture(autouse=True)
def _fake_embedder(settings):
    """Tests use the deterministic fake embedder (research R13); `model`-marked tests switch it."""
    settings.SEARCH = {
        **settings.SEARCH,
        "EMBEDDER": "fake",
        "QUERY_EMBED_BUDGET_MS": 5000,
        "ON_COMMIT": False,
    }
    cache.clear()  # throttles and cached query vectors
    yield
    cache.clear()


@pytest.fixture
def anon():
    return APIClient()


@pytest.fixture
def onnx(settings):
    """The real model, or a skip (CI sets REQUIRE_SEARCH_MODEL so it must run there)."""
    import os
    from pathlib import Path

    model_dir = Path(os.environ.get("SEARCH_MODEL_DIR", settings.SEARCH["MODEL_DIR"]))
    if not (model_dir / "model_quantized.onnx").is_file():
        repo_cache = Path(__file__).resolve().parents[4] / ".cache" / "models" / "e5-small"
        model_dir = repo_cache
    if not (model_dir / "model_quantized.onnx").is_file():
        if os.environ.get("REQUIRE_SEARCH_MODEL"):
            pytest.fail(f"search model missing in {model_dir} (REQUIRE_SEARCH_MODEL is set)")
        pytest.skip("search model not downloaded (`just search-model`)")
    settings.SEARCH = {**settings.SEARCH, "EMBEDDER": "onnx", "MODEL_DIR": str(model_dir)}
    yield embedder
