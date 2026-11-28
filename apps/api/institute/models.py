"""The partner institute (slice 016, data-model.md). Slice 011 adds the institute domain here."""

from __future__ import annotations

import datetime

from django.contrib.postgres.fields import ArrayField
from django.core.exceptions import ValidationError
from django.db import models
from wagtail.models import TranslatableMixin
from wagtail_localize.fields import SynchronizedField

from cms.models import BasePage, whatsapp_validator

INSTITUTE_SLUG = "institute"
WHATSAPP_MESSAGE_DEFAULT = "Hello Shreeji Tutorials, I would like to know about your classes."


class Weekday(models.IntegerChoices):
    """ISO weekdays (Monday = 1), as `datetime.date.isoweekday()` returns them."""

    MONDAY = 1, "Monday"
    TUESDAY = 2, "Tuesday"
    WEDNESDAY = 3, "Wednesday"
    THURSDAY = 4, "Thursday"
    FRIDAY = 5, "Friday"
    SATURDAY = 6, "Saturday"
    SUNDAY = 7, "Sunday"


class InstitutePage(BasePage):
    """The Shreeji Tutorials page at `/institute` (research R1).

    Created as an English draft by `setup_site` and `seed_cms`; links to it (menu, hero, band)
    stay hidden until an Editor publishes it (slice 017 fills it).
    """

    parent_page_types = ["cms.HomePage"]
    subpage_types: list[str] = []
    max_count_per_parent = 1

    class Meta:
        verbose_name = "Institute page"

    def clean(self) -> None:
        super().clean()
        if self.slug != INSTITUTE_SLUG:
            raise ValidationError(
                {"slug": f"The institute page's slug must be “{INSTITUTE_SLUG}”."}
            )


class PartnerInstitute(TranslatableMixin, models.Model):
    """The partner institute's contact, one per language (research R2).

    Text is translated; the number, phone and hours are synchronised from English.
    """

    name = models.CharField(max_length=80)
    address = models.TextField(max_length=300, blank=True)
    whatsapp_message = models.CharField(
        max_length=200,
        default=WHATSAPP_MESSAGE_DEFAULT,
        help_text="Typed into the visitor's WhatsApp when they tap “WhatsApp us”",
    )
    whatsapp = models.CharField(
        max_length=15,
        blank=True,
        validators=[whatsapp_validator],
        help_text="Digits only, with country code (e.g. 919876543210).",
    )
    phone = models.CharField(max_length=20, blank=True)
    opens_at = models.TimeField(null=True, blank=True, help_text="Indian time")
    closes_at = models.TimeField(null=True, blank=True, help_text="Indian time")
    open_days = ArrayField(
        models.PositiveSmallIntegerField(choices=Weekday.choices),
        default=list,
        blank=True,
        help_text="Leave empty to show the opening times without days",
    )

    override_translatable_fields = [
        SynchronizedField("whatsapp"),
        SynchronizedField("phone"),
        SynchronizedField("opens_at"),
        SynchronizedField("closes_at"),
        SynchronizedField("open_days"),
    ]

    class Meta(TranslatableMixin.Meta):
        verbose_name = "Partner institute"
        verbose_name_plural = "Partner institute"
        constraints = [
            models.UniqueConstraint(fields=["locale"], name="institute_partner_locale")
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.locale})"

    def clean(self) -> None:
        super().clean()
        errors: dict[str, str] = {}
        if (
            isinstance(self.opens_at, datetime.time)
            and isinstance(self.closes_at, datetime.time)
            and self.closes_at <= self.opens_at
        ):
            errors["closes_at"] = "The closing time must be after the opening time."
        days = list(self.open_days or [])
        if len(set(days)) != len(days):
            errors["open_days"] = "Choose each day only once."
        if errors:
            raise ValidationError(errors)
