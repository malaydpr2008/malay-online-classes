from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from cms.tasks import WebUnavailable, revalidate_web


class Command(BaseCommand):
    help = "Make the website refetch all CMS content now (contracts/revalidation.md)."

    def handle(self, *args: Any, **options: Any) -> None:
        if not settings.CMS_REVALIDATE_SECRET:
            raise CommandError("CMS_REVALIDATE_SECRET is not set.")
        try:
            status = revalidate_web.run()
        except WebUnavailable as exc:
            raise CommandError(f"The website did not answer: {exc}") from exc
        if status != 200:
            raise CommandError(f"The website refused the call (HTTP {status}). Check the secret.")
        self.stdout.write(self.style.SUCCESS("Website CMS cache expired."))
