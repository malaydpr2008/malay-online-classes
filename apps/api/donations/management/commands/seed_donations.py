"""Demo donation data (slice 009; dev and CI only, never production).

Sets a test UPI ID (`test@upi`, which no bank issues) so the donation card shows, and makes sure the
Donate page exists. `--no-vpa` clears the UPI ID (the missing-ID test); `--prefill` turns prefilled
amounts on. Idempotent.
"""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser

from cms import seed_content as content
from cms.models import SiteSettings
from donations.site_setup import ensure_donate_page

TEST_VPA = "test@upi"
TEST_PAYEE = "Malay Online Classes"


class Command(BaseCommand):
    help = "Seed a test UPI ID and the Donate page (dev/CI only)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--no-vpa", action="store_true", help="Clear the UPI ID instead")
        parser.add_argument("--prefill", action="store_true", help="Allow prefilled amounts")

    def handle(
        self, *args: Any, no_vpa: bool = False, prefill: bool = False, **options: Any
    ) -> None:
        if getattr(settings, "MOC_ENFORCE_PROD_CHECKS", False):
            raise CommandError("seed_donations never runs in production")
        site = SiteSettings.load()
        site.upi_vpa = "" if no_vpa else TEST_VPA
        site.upi_payee_name = TEST_PAYEE
        site.upi_prefill_amounts = prefill
        site.save()
        ensure_donate_page(
            {language: content.donate_body(texts) for language, texts in content.DONATE.items()}
        )
        state = "cleared" if no_vpa else f"{TEST_VPA} (prefill {'on' if prefill else 'off'})"
        self.stdout.write(self.style.SUCCESS(f"Donations seed complete: UPI ID {state}."))
