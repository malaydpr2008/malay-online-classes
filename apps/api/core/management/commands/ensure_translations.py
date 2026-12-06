"""Create the missing other-language copies of authors, categories, tags, subjects, instructors,
learning paths and testimonials (slice 018b, `core.translations`). `setup_site` runs the same on
every deploy."""

from typing import Any

from django.core.management.base import BaseCommand
from django.db import transaction

from core.translations import describe, ensure_all_copies


class Command(BaseCommand):
    help = "Create missing other-language copies of the snippets pages choose (idempotent)."

    @transaction.atomic
    def handle(self, *args: Any, **options: Any) -> None:
        self.stdout.write(self.style.SUCCESS(describe(ensure_all_copies())))
