"""`manage.py setu_check_names`: names under /institute that collide (slice 026c US4).

`setup_site` runs it on every deploy; a collision fails the step (an alert) and changes nothing.
"""

from __future__ import annotations

from typing import Any

from django.core.management.base import BaseCommand, CommandError

from institute.paths import child_slugs
from setu.addresses import RESERVED
from setu.models import Institute


def collisions() -> list[str]:
    pages = child_slugs()
    found: list[str] = []
    for slug in Institute.objects.order_by("slug").values_list("slug", flat=True):
        if slug in RESERVED:
            found.append(f"reserved: the institute address “{slug}” is a reserved word")
        if slug in pages:
            found.append(f"institute: the institute address “{slug}” is also a page under /institute")
    found += [
        f"page: the page “{slug}” under /institute uses a reserved word"
        for slug in sorted(pages - {"gallery"})
        if slug in RESERVED
    ]
    return found


class Command(BaseCommand):
    help = "List names under /institute that two things use; exit 1 when there is one."

    def handle(self, *args: Any, **options: Any) -> None:
        found = collisions()
        if found:
            raise CommandError("Names under /institute collide:\n" + "\n".join(found))
        self.stdout.write("Names under /institute: no collision.")
