"""`just layout-load` (slice 018a T040, SC-006): what saved blocks cost a page read.

Reads `/landing-sample` (seed_cms --layout-sample) through the page API N times, then the same body
with every saved block inlined (built in memory, never saved), and prints medians and query counts
for validation.md. Dev/CI only.
"""

from __future__ import annotations

import statistics
import time
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import translation
from wagtail.models import Locale

from cms.blocks.streams import saved_block_ids
from cms.models import SavedBlock, StandardPage


def _inline(raw: Any, held: dict[int, Any]) -> Any:
    """Raw stream data with each placement replaced by its saved block's raw content."""
    if isinstance(raw, list):
        return [_inline(item, held) for item in raw]
    if isinstance(raw, dict):
        if raw.get("type") == "saved_block" and raw.get("value") in held:
            return {**held[raw["value"]], "id": raw.get("id")}
        return {key: _inline(value, held) for key, value in raw.items()}
    return raw


class Command(BaseCommand):
    help = "Time the sample landing page with saved blocks vs the same blocks inlined."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--runs", type=int, default=20)
        parser.add_argument("--locale", default="en")

    def handle(self, *args: Any, runs: int, locale: str, **options: Any) -> None:
        from core.seeding import refuse_in_production

        refuse_in_production("layout_timing")
        page = StandardPage.objects.filter(
            slug="landing-sample", locale__language_code="en"
        ).first()
        if page is None:
            raise CommandError("Run `seed_cms --layout-sample` first.")
        if locale != "en":
            page = page.get_translation_or_none(Locale.objects.get(language_code=locale)) or page
        stream = page.body.stream_block
        raw = list(page.body.raw_data)
        ids = set(saved_block_ids(raw))
        held = {
            saved.pk: next(iter(saved.content.raw_data))
            for saved in SavedBlock.objects.filter(pk__in=ids)
        }
        inlined = _inline(raw, held)  # English content: the timing, not the words, matters here

        rows = []
        for label, data in (("saved blocks", raw), ("inlined", inlined)):
            timings, queries = [], 0
            for _ in range(runs):
                fresh = stream.to_python(data)  # a fresh value each run: nothing cached between
                with translation.override(locale), CaptureQueriesContext(connection) as captured:
                    started = time.perf_counter()
                    stream.get_api_representation(fresh)
                    timings.append((time.perf_counter() - started) * 1000)
                queries = len(captured)
            rows.append((label, statistics.median(timings), max(timings), queries))

        self.stdout.write(f"/landing-sample ({locale}), {runs} runs, {len(ids)} saved block(s)")
        self.stdout.write(f"{'body':<14}{'median ms':>11}{'max ms':>9}{'queries':>9}")
        for label, median, worst, queries in rows:
            self.stdout.write(f"{label:<14}{median:>11.1f}{worst:>9.1f}{queries:>9}")
