"""Turning text into meaning vectors (slice 010, research R4, R13).

Backends, chosen by ``settings.SEARCH["EMBEDDER"]``:
- ``onnx``: multilingual-e5-small (int8 ONNX) loaded only from ``MODEL_DIR``; nothing leaves the
  server (FR-026).
- ``fake``: deterministic hashed bag-of-words vectors for tests (texts that share words are
  "similar").
- ``off``: no meaning matching; search is lexical only (FR-004).

The model loads once per process. Query embeddings are cached in Redis by a hash of the normalised
query (no user, session or IP: research R12) and must arrive within ``QUERY_EMBED_BUDGET_MS``;
otherwise the caller gets ``None`` and searches by words only.
"""

from __future__ import annotations

import hashlib
import logging
import re
import threading
from concurrent.futures import Future, ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from pathlib import Path
from typing import Literal, Protocol

import numpy as np
from django.conf import settings
from django.core.cache import cache

log = logging.getLogger(__name__)

DIM = 384
MAX_TOKENS = 512
Role = Literal["query", "passage"]


class Backend(Protocol):
    model_id: str

    def embed(self, texts: list[str], role: Role) -> np.ndarray: ...


class FakeBackend:
    """Hashed bag of words: stable across processes, normalised, no model files needed."""

    model_id = "fake"

    def embed(self, texts: list[str], role: Role) -> np.ndarray:
        out = np.zeros((len(texts), DIM), dtype=np.float32)
        for row, text in enumerate(texts):
            for word in re.findall(r"\w+", text.lower()):
                digest = hashlib.blake2b(word.encode(), digest_size=4).digest()
                out[row, int.from_bytes(digest[:2], "big") % DIM] += 1.0 if digest[2] & 1 else -1.0
        return _normalise(out)


class OnnxBackend:
    """multilingual-e5-small, per its model card: role prefixes, mean pooling, L2 norm."""

    def __init__(self, model_dir: Path) -> None:
        import onnxruntime as ort
        from tokenizers import Tokenizer

        model = model_dir / "model_quantized.onnx"
        if not model.is_file():
            raise FileNotFoundError(f"search model missing: {model} (run `just search-model`)")
        self.tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=MAX_TOKENS)
        self.tokenizer.enable_padding()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2  # a search must not take every core of a 4-core server
        options.inter_op_num_threads = 1
        options.enable_cpu_mem_arena = (
            False  # spike T006: the arena kept ~150 MB of peak buffers per process
        )
        options.enable_mem_pattern = False
        self.session = ort.InferenceSession(str(model), options, providers=["CPUExecutionProvider"])
        self.input_names = {i.name for i in self.session.get_inputs()}
        revision = (
            (model_dir / "REVISION").read_text().strip()
            if (model_dir / "REVISION").exists()
            else "?"
        )
        self.model_id = f"{settings.SEARCH['MODEL_ID']}:{revision[-12:]}"[:64]

    def embed(self, texts: list[str], role: Role) -> np.ndarray:
        encodings = self.tokenizer.encode_batch([f"{role}: {text}" for text in texts])
        ids = np.array([e.ids for e in encodings], dtype=np.int64)
        mask = np.array([e.attention_mask for e in encodings], dtype=np.int64)
        feeds = {"input_ids": ids, "attention_mask": mask}
        if "token_type_ids" in self.input_names:
            feeds["token_type_ids"] = np.zeros_like(ids)
        hidden = self.session.run(None, feeds)[0]  # (batch, tokens, 384)
        weights = mask[..., None].astype(np.float32)
        pooled = (hidden * weights).sum(axis=1) / np.clip(weights.sum(axis=1), 1e-9, None)
        return _normalise(pooled.astype(np.float32))


def _normalise(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.clip(norms, 1e-9, None)


_lock = threading.Lock()
_backend: Backend | None = None
_backend_name: str | None = None
_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="search-embed")


def backend_name() -> str:
    return str(settings.SEARCH["EMBEDDER"]).lower()


def get_backend() -> Backend | None:
    """The process's backend (loaded once); ``None`` when meaning matching is off."""
    global _backend, _backend_name
    name = backend_name()
    if name == "off":
        return None
    with _lock:
        if _backend is None or _backend_name != name:
            if name == "fake":
                _backend = FakeBackend()
            elif name == "onnx":
                _backend = OnnxBackend(Path(settings.SEARCH["MODEL_DIR"]))
            else:
                raise ValueError(f"unknown SEARCH_EMBEDDER {name!r}")
            _backend_name = name
        return _backend


def model_id() -> str | None:
    """Identifier stored with each embedding; a change makes every embedding pending."""
    try:
        backend = get_backend()
    except Exception:
        log.exception("search embedder failed to load")
        return None
    return backend.model_id if backend else None


def embed_passages(texts: list[str]) -> np.ndarray:
    backend = get_backend()
    if backend is None:
        raise RuntimeError("meaning matching is off")
    return backend.embed(texts, "passage")


def normalise_query(text: str) -> str:
    return " ".join(text.lower().split())[: int(settings.SEARCH["MAX_QUERY_CHARS"])]


def _cache_key(text: str) -> str:
    return "search:qv:" + hashlib.sha256(f"{backend_name()}|{text}".encode()).hexdigest()


def _compute_query(text: str) -> list[float]:
    backend = get_backend()
    if backend is None:
        raise RuntimeError("meaning matching is off")
    return [float(x) for x in backend.embed([text], "query")[0]]


def embed_query(
    text: str, *, budget_ms: int | None = None, use_cache: bool = True
) -> list[float] | None:
    """The query's vector, or ``None`` when meaning matching is off, failing or over budget."""
    if backend_name() == "off":
        return None
    query = normalise_query(text)
    if not query:
        return None
    key = _cache_key(query)
    if use_cache:
        cached = cache.get(key)
        if cached is not None:
            return list(cached)
    budget = (
        budget_ms if budget_ms is not None else int(settings.SEARCH["QUERY_EMBED_BUDGET_MS"])
    ) / 1000
    future: Future[list[float]] = _executor.submit(_compute_query, query)
    try:
        vector = future.result(timeout=budget)
    except FutureTimeout:
        # keeps running: a cold model finishes loading in the background for the next search
        log.info("search query embedding over budget (%.0f ms)", budget * 1000)
        return None
    except Exception:
        log.exception("search query embedding failed")
        return None
    if use_cache:
        cache.set(key, vector, 24 * 3600)
    return vector


def warm_up() -> None:
    """Load the model and run one query (gunicorn ``post_worker_init``), so searches start fast."""
    try:
        embed_query("warm up", budget_ms=60_000, use_cache=False)
    except Exception:  # never stop a worker from starting
        log.exception("search warm-up failed")
