"""First-deploy content for production (slice 014, FR-024, research R10).

The site's own pages (home, legal, donate, about, menus, footer) plus the courses and Answers
sections, with no demo course, Question, user, like, donation report or UPI ID. Idempotent:
existing content is left alone.

`seed_cms` also writes the owner's facts about the partner institute (slice 016, research R9):
the Partner institute record, the two teachers and the `/institute` page as a draft.

Every translatable snippet Hindi pages choose gets its missing copy in the other language (slice
018b, `core.translations`); the counts line shows what a deploy added.

It also registers the Telegram bot when its token is set (slice 020, `telegram_setup`), and checks
that no two things use one name under /institute (slice 026c, `setu_check_names`).
"""

from typing import Any

from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction

from core.translations import describe, ensure_all_copies
from courses.site_setup import ensure_courses_index
from qa.site_setup import ensure_answers_index


class Command(BaseCommand):
    help = "Create the site's own pages and sections for a new production site (no demo content)."

    def handle(self, *args: Any, **options: Any) -> None:
        with transaction.atomic():
            call_command("seed_cms", stdout=self.stdout)
            ensure_courses_index()
            ensure_answers_index()
            self.stdout.write(f"Snippet translations: {describe(ensure_all_copies())}")
        # Outside the transaction: it calls Telegram, and its failure must not undo the content
        call_command("telegram_setup", stdout=self.stdout)
        # Last: a collision under /institute fails the step (an alert) but changes nothing (026c)
        call_command("setu_check_names", stdout=self.stdout)
        self.stdout.write(self.style.SUCCESS("Site setup complete (no demo content)."))
