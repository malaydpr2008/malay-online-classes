"""Gunicorn settings (slice 010, research R4): each worker loads the search model before its first
request, so no visitor pays the load time (`search.embedder.warm_up`)."""

import os
from typing import Any

# Searches mostly wait on PostgreSQL: threads let each process serve several at once while sharing
# one copy of the search model (slice 010, validation.md § SC-002). Django is thread-safe.
worker_class = "gthread"
threads = 4
# Home server sizing (slice 014, research R8): 3 processes x 4 threads on 4 cores / 8 threads; each
# process holds one copy of the search model (~400 MB), so more workers cost RAM, not speed.
workers = int(os.environ.get("GUNICORN_WORKERS", "3"))
timeout = 60
graceful_timeout = 30
# Longer than the router (Caddy, 2 min) and the web server (4 s) keep an idle connection. With
# gunicorn's 2 s they could send a request on one the API was just closing: an error page.
keepalive = 125
# Recycle a worker now and then to bound slow memory growth; jitter spreads the restarts out.
max_requests = 2000
max_requests_jitter = 200


def post_worker_init(worker: Any) -> None:
    from search.embedder import warm_up

    warm_up()
