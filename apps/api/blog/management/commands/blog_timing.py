"""Blog read timings at the current volume (slice 018 SC-002; dev and CI only).

    manage.py blog_timing [--runs 5]

Times the API views the web reads (the blog home, list page 1, a deep list page, a category list,
an article) through the Django test client with the response cache cleared before each run, so
every number is the database and serialisation work of a cache miss. Prints the median per
request and the number of SQL queries, as a table for `validation.md`.
"""

from __future__ import annotations

import statistics
import time
from typing import Any

from django.conf import settings
from django.core.cache import cache
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext

from blog import public
from blog.models import BlogCategory
from core.seeding import refuse_in_production


def _host() -> str:
    """A host this deployment accepts (outside tests it refuses the test client's "testserver")."""
    named = [h for h in settings.ALLOWED_HOSTS if h != "*" and not h.startswith(".")]
    return named[0] if named else "localhost"


class Command(BaseCommand):
    help = "Time the blog's list and article API reads (cache misses) at the current volume"

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument("--runs", type=int, default=5)

    def handle(self, *args: Any, **options: Any) -> None:
        refuse_in_production("blog_timing")
        listed = public.listed("en")
        total = listed.count()
        if not total:
            raise CommandError("No public articles: run `just seed-blog` (with --volume N) first.")
        pages = public.page_count(total)
        deep = max(1, min(pages, 400))
        newest = listed.first()
        category = BlogCategory.objects.filter(locale__language_code="en").first()
        requests: list[tuple[str, str, dict[str, Any]]] = [
            ("blog home", "/api/v1/blog/", {}),
            ("list page 1", "/api/v1/blog/articles/", {}),
            (f"list page {deep}", "/api/v1/blog/articles/", {"page": deep}),
            ("list page 1 (hi)", "/api/v1/blog/articles/", {"locale": "hi"}),
            (
                "category list",
                "/api/v1/blog/articles/",
                {"category": category.slug if category else ""},
            ),
            ("article", f"/api/v1/blog/articles/{newest.slug}/" if newest else "", {}),
            ("feed (en)", "/api/v1/blog/feed/", {}),
        ]
        client = Client(HTTP_HOST=_host())
        self.stdout.write(f"{total} public articles for English readers, {pages} list pages")
        self.stdout.write(f"{'request':<20} {'median ms':>10} {'queries':>8}")
        for label, url, params in requests:
            if not url:
                continue
            client.get(url, params)  # warm renditions and connections
            times, queries = [], 0
            for _ in range(options["runs"]):
                cache.clear()
                with CaptureQueriesContext(connection) as captured:
                    start = time.perf_counter()
                    response = client.get(url, params)
                    times.append((time.perf_counter() - start) * 1000)
                if response.status_code != 200:
                    raise CommandError(f"{label}: HTTP {response.status_code}")
                queries = len(captured.captured_queries)
            self.stdout.write(f"{label:<20} {statistics.median(times):>10.0f} {queries:>8}")
