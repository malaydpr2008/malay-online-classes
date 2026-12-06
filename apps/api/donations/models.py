"""Donations (slice 009): the Donate page and self-reported donations (data-model.md)."""

from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from cms.models import BasePage
from core.models import TimeStampedModel

DONATE_SLUG = "donate"
MIN_PAISE = 100  # ₹1
MAX_PAISE = 100_000_000  # ₹10,00,000
NAME_MAX = 60
MESSAGE_MAX = 280
UTM_MAX = 100


class DonationIntent(TimeStampedModel):
    """“I donated”: optional and self-reported (UPI has no callback without a gateway).

    Deliberately anonymous (FR-015): no account, email, phone, IP or user agent, and no
    `created_by`. Shown on the supporters wall only when the Donor opted in, gave a name and an
    Admin approved it (`donations.services`, research R8 to R10).
    """

    amount_paise = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(MIN_PAISE), MaxValueValidator(MAX_PAISE)],
    )
    name = models.CharField(max_length=NAME_MAX, blank=True)
    message = models.CharField(max_length=MESSAGE_MAX, blank=True)
    show_on_wall = models.BooleanField(default=False)
    utm_source = models.CharField(max_length=UTM_MAX, blank=True)
    utm_medium = models.CharField(max_length=UTM_MAX, blank=True)
    utm_campaign = models.CharField(max_length=UTM_MAX, blank=True)
    flagged = models.BooleanField(
        default=False, help_text="The name or message has a link or a blocked word"
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    wall_approved_at = models.DateTimeField(null=True, blank=True)
    wall_approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name = "donation report"
        permissions = [("review_donationintent", "Can review donation reports")]
        indexes = [
            models.Index(
                fields=["-wall_approved_at"],
                name="donation_wall_idx",
                condition=Q(wall_approved_at__isnull=False),
            )
        ]

    def __str__(self) -> str:
        # the audit log's label: never the Donor's text
        return f"Donation report #{self.pk}"

    @property
    def can_go_on_wall(self) -> bool:
        return self.show_on_wall and bool(self.name.strip())

    @property
    def on_wall(self) -> bool:
        return self.can_go_on_wall and self.wall_approved_at is not None


class DonatePage(BasePage):
    """“Our goals & donate”: the page the /donate web route renders (research R1).

    One per language, directly under the home page, slug fixed to `donate` (reserved for this type).
    Its body uses the normal page block library.
    """

    page_description = (
        "The donate page (/donate): UPI payment, goals and supporters. One per language."
    )

    parent_page_types = ["cms.HomePage"]
    subpage_types: list[str] = []
    max_count_per_parent = 1

    class Meta:
        verbose_name = "Donate page"

    def clean(self) -> None:
        super().clean()
        if self.slug != DONATE_SLUG:
            raise ValidationError({"slug": f"The donate page's slug must be “{DONATE_SLUG}”."})
