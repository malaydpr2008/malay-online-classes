"""Public read timings, for the two-way language rule (slice 018d SC-004; dev and CI only).

    manage.py language_timing [--runs 5]

Times the API views whose reads slice 018d rebuilds (catalog, rows, a course, a lesson, the Answers
list, a Question, a CMS page by path, the course and lesson sitemaps) in English and Hindi, through
the Django test client with the response cache cleared before each run, so every number is the
database and serialisation work of a cache miss. Prints the median per request and the number of
SQL queries, as a table for `validation.md`. Run it on `main` and on the slice branch with the same
seed (`seed_courses --hindi-only N` on both: on `main` those rows are simply not read).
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

from core.seeding import refuse_in_production
from courses.public import public_courses, public_lessons
from qa.public import public_questions


def _host() -> str:
    """A host this deployment accepts (outside tests it refuses the test client's "testserver")."""
    named = [h for h in settings.ALLOWED_HOSTS if h != "*" and not h.startswith(".")]
    return named[0] if named else "localhost"


class Command(BaseCommand):
    help = "Time the public reads slice 018d changes (cache misses), in English and Hindi"

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument("--runs", type=int, default=5)
        parser.add_argument("--course", default="algebra-basics")
        parser.add_argument("--path", default="/about", help="a CMS page path")

    def handle(self, *args: Any, **options: Any) -> None:
        refuse_in_production("language_timing")
        course = public_courses().filter(slug=options["course"]).first()
        if course is None:
            raise CommandError(f"No public course {options['course']!r}: run `just seed-courses`.")
        lessons = public_lessons(course)
        question = public_questions().order_by("pk").first()
        reads: list[tuple[str, str, dict[str, Any]]] = [
            ("catalog page 1", "/api/v1/courses/", {}),
            ("catalog rows", "/api/v1/courses/rows/", {}),
            ("course", f"/api/v1/courses/{course.slug}/", {}),
            (
                "lesson",
                f"/api/v1/courses/{course.slug}/lessons/{lessons[0].slug}/" if lessons else "",
                {},
            ),
            ("answers page 1", "/api/v1/questions/", {}),
            ("question", f"/api/v1/questions/{question.slug}/" if question else "", {}),
            ("cms page", "/api/v1/cms/pages/resolve/", {"path": options["path"]}),
            ("sitemap courses", "/api/v1/seo/sitemap/courses/", {}),
            ("sitemap lessons", "/api/v1/seo/sitemap/lessons/", {}),
        ]
        client = Client(HTTP_HOST=_host())
        self.stdout.write(
            f"{public_courses().count()} public courses; course {course.slug!r} with "
            f"{len(lessons)} public lessons"
        )
        self.stdout.write(f"{'request':<22} {'lang':<4} {'median ms':>10} {'queries':>8}")
        for label, url, params in reads:
            if not url:
                self.stdout.write(f"{label:<22} (skipped: nothing to read)")
                continue
            for language in ("en", "hi"):
                query = {**params, "locale": language}
                client.get(url, query)  # warm renditions and connections
                times, queries = [], 0
                for _ in range(options["runs"]):
                    cache.clear()
                    with CaptureQueriesContext(connection) as captured:
                        start = time.perf_counter()
                        response = client.get(url, query)
                        times.append((time.perf_counter() - start) * 1000)
                    if response.status_code != 200:
                        raise CommandError(f"{label} ({language}): HTTP {response.status_code}")
                    queries = len(captured.captured_queries)
                self.stdout.write(
                    f"{label:<22} {language:<4} {statistics.median(times):>10.0f} {queries:>8}"
                )
