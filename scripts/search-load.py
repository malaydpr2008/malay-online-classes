#!/usr/bin/env python3
"""Search speed check for slice 010 SC-002/SC-003: p50/p95 of GET /api/v1/search/ at 1 and N clients.

Against a local stack with the SC-002 library (`manage.py seed_search_volume`), never a real site.
Standard library only. Queries mix English, Hindi, typos and question-style text; a unique suffix
defeats the query-embedding cache unless --cached is given. Times are measured at the client over
loopback, i.e. an upper bound of the server's time.

    python scripts/search-load.py --base http://127.0.0.1:8090 --requests 300 --clients 10
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import threading
import time
import urllib.parse
import urllib.request

QUERIES = [
    "algebra", "python loops", "fraction", "speed velocity", "photosynthesis", "triangle area",
    "algbra", "pyhton", "variabel", "fractoin", "equatoins", "negetive numbers",
    "बीजगणित", "पायथन", "भिन्न", "चाल और वेग", "त्रिभुज का क्षेत्रफल", "समीकरण",
    "how do I solve quadratic equations", "how can I repeat code in python",
    "why is any number to the power zero one", "how do plants make food",
]  # fmt: skip


def one(base: str, query: str, locale: str) -> tuple[float, int, bool]:
    url = f"{base}/api/v1/search/?" + urllib.parse.urlencode({"q": query, "locale": locale})
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            body = json.loads(response.read())
            status = response.status
    except urllib.error.HTTPError as error:
        return (time.perf_counter() - started) * 1000, error.code, False
    return (time.perf_counter() - started) * 1000, status, bool(body.get("semantic"))


def run(base: str, total: int, clients: int, cached: bool) -> dict[str, float]:
    times: list[float] = []
    errors = semantic = 0
    lock = threading.Lock()
    counter = iter(range(total))
    rng = random.Random(7)

    def worker() -> None:
        nonlocal errors, semantic
        for n in counter:
            query = rng.choice(QUERIES)
            if not cached:
                query = f"{query} {n % 97}"  # a new text each time: the embedding is computed
            ms, status, used = one(base, query, rng.choice(["en", "en", "hi"]))
            with lock:
                times.append(ms)
                errors += status != 200
                semantic += used

    threads = [threading.Thread(target=worker) for _ in range(clients)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    times.sort()
    return {
        "clients": clients,
        "requests": len(times),
        "p50": statistics.median(times),
        "p95": times[int(len(times) * 0.95) - 1],
        "max": times[-1],
        "errors": errors,
        "semantic": semantic,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", default="http://127.0.0.1:8090")
    parser.add_argument("--requests", type=int, default=300)
    parser.add_argument("--clients", type=int, default=10)
    parser.add_argument("--cached", action="store_true", help="repeat exact queries (cache hits)")
    args = parser.parse_args()
    one(args.base, "warm up", "en")
    for clients in (1, args.clients):
        result = run(args.base, args.requests, clients, args.cached)
        print(
            f"clients {result['clients']:>2}  n {result['requests']}  p50 {result['p50']:.0f} ms  "
            f"p95 {result['p95']:.0f} ms  max {result['max']:.0f} ms  errors {result['errors']}  "
            f"semantic {result['semantic']}/{result['requests']}"
        )


if __name__ == "__main__":
    main()
