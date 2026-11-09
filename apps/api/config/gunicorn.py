"""Gunicorn settings (slice 010, research R4): each worker loads the search model before its first
request, so no visitor pays the load time (`search.embedder.warm_up`)."""

from typing import Any


def post_worker_init(worker: Any) -> None:
    from search.embedder import warm_up

    warm_up()
