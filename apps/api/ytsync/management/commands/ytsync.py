"""Sync linked YouTube playlists now, in this process (`just yt-sync`)."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from ytsync.models import PlaylistLink, Trigger
from ytsync.sync import run, units_today


class Command(BaseCommand):
    help = "Sync every linked playlist (or --link ID) and print the YouTube units used"

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument("--link", type=int, help="Only this link id")
        parser.add_argument("--fixtures-variant", default="",
                            help="Recorded-response variant (dev/CI only), e.g. v2")  # fmt: skip

    def handle(self, *args: Any, **options: Any) -> None:
        variant = options["fixtures_variant"]
        if variant and not settings.YOUTUBE_FIXTURES:
            raise CommandError(
                "--fixtures-variant needs YOUTUBE_FIXTURES (development and CI only)"
            )
        links = PlaylistLink.objects.order_by("pk")
        if options["link"]:
            links = links.filter(pk=options["link"])
        total = 0
        for link in links:
            result = run(link, trigger=Trigger.MANUAL, variant=variant)
            total += result.units
            summary = ", ".join(f"{k} {v}" for k, v in (result.summary or {}).items())
            self.stdout.write(
                f"{link.playlist_id}: {result.outcome} · {result.units} units"
                + (f" · {summary}" if summary else "")
                + (f" · {result.error}" if result.error else "")
            )
        self.stdout.write(f"Total {total} units; {units_today()} used today "
                          f"(ceiling {settings.YOUTUBE_DAILY_UNIT_CEILING})")  # fmt: skip
