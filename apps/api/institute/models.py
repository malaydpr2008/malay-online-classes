"""The partner institute (slice 016, data-model.md). Slice 011 adds the institute domain here."""

from __future__ import annotations

import datetime
from urllib.parse import urlsplit

from django.contrib.postgres.fields import ArrayField
from django.core.exceptions import ValidationError
from django.db import models
from wagtail.admin.panels import FieldPanel
from wagtail.fields import StreamField
from wagtail.models import TranslatableMixin
from wagtail_localize.fields import SynchronizedField

from cms.blocks.institute_gallery import GalleryPhotoBlock, StudentWorkBlock
from cms.blocks.video import VideoBlock
from cms.models import BasePage, whatsapp_validator

INSTITUTE_SLUG = "institute"
GALLERY_SLUG = "gallery"
MAP_LINK_MESSAGE = (
    "Paste a Google Maps link (https://maps.app.goo.gl/… or https://www.google.com/maps/…)."
)


def map_link_validator(value: str) -> None:
    """A Google Maps share or place link (017 research R3): the only map URL the site links to."""
    if not value:
        return
    parts = urlsplit(value)
    host = (parts.hostname or "").lower()
    path = parts.path or ""
    allowed = (
        host == "maps.app.goo.gl"
        or host == "maps.google.com"
        or (host == "goo.gl" and path.startswith("/maps"))
        or (host in ("google.com", "www.google.com") and path.startswith("/maps"))
    )
    if parts.scheme != "https" or not allowed:
        raise ValidationError(MAP_LINK_MESSAGE)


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
    """The Shreeji Tutorials page at `/institute` (016 research R1, 017 research R8).

    `setup_site` and `seed_cms` fill it with the default composition and publish it once, while it
    has never been published; after that only people change it. Links to it (menu, hero, band)
    hide whenever it is not live.
    """

    page_description = (
        "Shreeji Tutorials' page (/institute): programs, teachers, contact. One per language."
    )

    parent_page_types = ["cms.HomePage"]
    subpage_types = ["institute.InstituteGalleryPage"]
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
    map_link = models.URLField(
        max_length=300,
        blank=True,
        validators=[map_link_validator],
        help_text=(
            "Paste the institute's Google Maps share link. Empty: “Get directions” searches "
            "Maps for the address."
        ),
    )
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
        SynchronizedField("map_link"),
        SynchronizedField("opens_at"),
        SynchronizedField("closes_at"),
        SynchronizedField("open_days"),
    ]

    class Meta(TranslatableMixin.Meta):
        verbose_name = "Partner institute"
        verbose_name_plural = "Partner institute"
        constraints = [models.UniqueConstraint(fields=["locale"], name="institute_partner_locale")]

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


class InstituteGalleryPage(BasePage):
    """`/institute/gallery`: the full collections (017 research R4).

    Block #36 on `/institute` shows a selection of the **live** version of this page, so publishing
    it is the one switch for the whole gallery. The setup creates it as an empty draft.
    """

    page_description = "The institute's gallery: photos, student work and films, under /institute."

    photos = StreamField(
        [("photo", GalleryPhotoBlock())], blank=True, max_num=60, verbose_name="Institute photos"
    )
    student_work = StreamField([("work", StudentWorkBlock())], blank=True, max_num=120)
    films = StreamField(
        [("film", VideoBlock())], blank=True, max_num=24, verbose_name="Films by Malay Dixit"
    )

    parent_page_types = ["institute.InstitutePage"]
    subpage_types: list[str] = []
    max_count_per_parent = 1

    content_panels = [
        *BasePage.content_panels,
        FieldPanel("photos"),
        FieldPanel("student_work"),
        FieldPanel("films"),
    ]

    class Meta:
        verbose_name = "Institute gallery page"

    def clean(self) -> None:
        super().clean()
        if self.slug != GALLERY_SLUG:
            raise ValidationError({"slug": f"The gallery page's slug must be “{GALLERY_SLUG}”."})
