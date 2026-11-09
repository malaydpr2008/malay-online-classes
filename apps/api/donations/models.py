"""Donations (slice 009): the Donate page; donation reports arrive with US3."""

from __future__ import annotations

from django.core.exceptions import ValidationError

from cms.models import BasePage

DONATE_SLUG = "donate"


class DonatePage(BasePage):
    """“Our goals & donate”: the page the /donate web route renders (research R1).

    One per language, directly under the home page, slug fixed to `donate` (reserved for this type).
    Its body uses the normal page block library.
    """

    parent_page_types = ["cms.HomePage"]
    subpage_types: list[str] = []
    max_count_per_parent = 1

    class Meta:
        verbose_name = "Donate page"

    def clean(self) -> None:
        super().clean()
        if self.slug != DONATE_SLUG:
            raise ValidationError({"slug": f"The donate page's slug must be “{DONATE_SLUG}”."})
