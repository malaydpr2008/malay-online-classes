"""Gunicorn settings (slice 010, research R4): each worker loads the search model before its first
request, so no visitor pays the load time (`search.embedder.warm_up`)."""

from typing import Any

# Searches mostly wait on PostgreSQL: threads let each process serve several at once while sharing
# one copy of the search model (slice 010, validation.md § SC-002). Django is thread-safe.
worker_class = "gthread"
threads = 4


def post_worker_init(worker: Any) -> None:
    from search.embedder import warm_up

    warm_up()
