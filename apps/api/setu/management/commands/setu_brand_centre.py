"""`manage.py setu_brand_centre <slug> | --clear`: the owner marks Shreeji Tutorials' own centre
(slice 026c)."""

from __future__ import annotations

from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser

from setu import services
from setu.models import Institute


class Command(BaseCommand):
    help = "Mark an institute as Shreeji Tutorials' own centre, or clear the mark."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("slug", nargs="?", help="The institute's address name")
        parser.add_argument("--clear", action="store_true", help="No institute is the centre")

    def handle(
        self, *args: Any, slug: str | None = None, clear: bool = False, **options: Any
    ) -> None:
        if clear:
            services.clear_brand_centre(None)
            self.stdout.write("No institute is Shreeji Tutorials' own centre now.")
            return
        if not slug:
            raise CommandError("Give an institute's address name, or --clear.")
        institute = Institute.objects.filter(slug=slug).first()
        if institute is None:
            raise CommandError(f"No institute at {slug}.")
        try:
            services.mark_brand_centre(institute, None)
        except services.Refused as refused:
            raise CommandError(f"Refused: {refused.code}") from refused
        self.stdout.write(f"{institute.name} is Shreeji Tutorials' own centre.")
