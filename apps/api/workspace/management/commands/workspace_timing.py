"""Time the workspace's numbers on the current database (SC-002; `just workspace-load`).

Run after `seed_workspace --volume`. Prints the cold (computed) and warm (cached) time of the
dashboard's KPIs and of the course report, per period. Development and CI only.
"""

from __future__ import annotations

from time import perf_counter
from typing import Any

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management.base import BaseCommand

from core.seeding import refuse_in_production
from courses.public import public_courses
from learning.models import LessonProgress
from workspace import hindi, metrics, periods


def _timed(build: Any) -> float:
    start = perf_counter()
    build()
    return (perf_counter() - start) * 1000


class Command(BaseCommand):
    help = "Print cold and warm timings of the workspace's numbers (development and CI only)"

    def handle(self, *args: Any, **options: Any) -> None:
        refuse_in_production("workspace_timing")
        courses = list(public_courses())
        self.stdout.write(
            f"{get_user_model().objects.count()} accounts, {LessonProgress.objects.count()} "
            f"progress records, {len(courses)} public courses"
        )
        for key in ("7", "30", "90", "all"):
            period = periods.from_key(key)
            cache.clear()
            lines = []
            if key != "all":
                cold = _timed(lambda p=period: metrics.cached_kpis(p, courses))
                warm = _timed(lambda p=period: metrics.cached_kpis(p, courses))
                lines.append(f"dashboard KPIs cold {cold:.0f} ms, warm {warm:.1f} ms")
            cold = _timed(lambda p=period: metrics.cached_course_report(p, courses, "all"))
            warm = _timed(lambda p=period: metrics.cached_course_report(p, courses, "all"))
            lines.append(f"course report cold {cold:.0f} ms, warm {warm:.1f} ms")
            self.stdout.write(f"{period.label}: " + "; ".join(lines))
        self._hindi()

    def _hindi(self) -> None:
        """Hindi to update (slice 018c SC-004): the dashboard count and the full list."""
        admin = get_user_model().objects.filter(is_superuser=True).first()
        if admin is None:
            self.stdout.write("Hindi to update: no superuser to time with")
            return
        counted = _timed(lambda: hindi.count(admin))
        listed = _timed(lambda: hindi.waiting(admin))
        self.stdout.write(
            f"Hindi to update: {hindi.count(admin)} waiting; count {counted:.0f} ms, "
            f"list {listed:.0f} ms"
        )
