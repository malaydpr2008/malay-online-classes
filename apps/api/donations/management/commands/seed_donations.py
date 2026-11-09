"""Demo donation data (slice 009; dev and CI only, never production).

Sets a test UPI ID (`test@upi`, which no bank issues) so the donation card shows, and makes sure the
Donate page exists, and adds 12 sample reports in every review state (tagged
`utm_campaign=seed`): 2 approved for the supporters wall, 1 waiting, 1 opted in without a name,
1 flagged. `--no-vpa` clears the UPI ID (the missing-ID test); `--prefill` turns prefilled amounts
on. Idempotent.
"""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.utils import timezone

from cms import seed_content as content
from cms.models import SiteSettings
from donations.models import DonationIntent
from donations.site_setup import ensure_donate_page

TEST_VPA = "test@upi"
TEST_PAYEE = "Malay Online Classes"
SEED_CAMPAIGN = "seed"
# (name, message, show_on_wall, amount in rupees or None, approved, verified, flagged)
REPORTS = [
    ("Sample supporter A", "Thank you for the free maths lessons.", True, 500, True, True, False),
    ("Sample supporter B", "Keep going!", True, None, True, False, False),
    ("Sample supporter C", "Waiting for review.", True, 250, False, False, False),
    ("", "No name given.", True, 100, False, False, False),
    ("Sample supporter D", "see www.spam.com", True, None, False, False, True),
    *[(f"Private donor {n}", "", False, 100 * n, False, n % 2 == 0, False) for n in range(1, 8)],
]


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
        self.seed_reports()
        state = "cleared" if no_vpa else f"{TEST_VPA} (prefill {'on' if prefill else 'off'})"
        self.stdout.write(self.style.SUCCESS(f"Donations seed complete: UPI ID {state}."))

    @staticmethod
    def seed_reports() -> None:
        if DonationIntent.objects.filter(utm_campaign=SEED_CAMPAIGN).exists():
            return
        now = timezone.now()
        for name, message, wall, rupees, approved, verified, flagged in REPORTS:
            DonationIntent.objects.create(
                name=name,
                message=message,
                show_on_wall=wall,
                amount_paise=None if rupees is None else rupees * 100,
                utm_campaign=SEED_CAMPAIGN,
                flagged=flagged,
                verified_at=now if verified else None,
                wall_approved_at=now if approved else None,
            )
