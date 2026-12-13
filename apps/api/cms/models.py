"""CMS content model (specs/002-cms-core-home/data-model.md)."""

from __future__ import annotations

import secrets
from typing import Any

from django import forms
from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.utils import timezone
from django.utils.http import urlencode
from wagtail import blocks
from wagtail.admin.forms import WagtailAdminPageForm
from wagtail.admin.panels import FieldPanel, MultiFieldPanel
from wagtail.contrib.settings.models import BaseGenericSetting, register_setting
from wagtail.fields import StreamField
from wagtail.models import (
    DraftStateMixin,
    LockableMixin,
    Page,
    PreviewableMixin,
    RevisionMixin,
    TranslatableMixin,
    WorkflowMixin,
)
from wagtail_headless_preview.models import HeadlessPreviewMixin
from wagtail_localize.fields import SynchronizedField

from core.slugs import SlugFromTitleMixin
from engagement.profanity import starter_words

from . import starters
from .blocks import PageBodyBlock, SavedContentBlock
from .blocks.common import LinkBlock, link_payload
from .paths import DEFAULT_LANGUAGE, LANGUAGES, RESERVED_SLUGS

# Reserved slugs that one page type may take: its web route renders that page (009 research R1).
RESERVED_SLUG_OWNERS = {
    "donate": "donations.DonatePage",
    "blog": "blog.BlogIndexPage",
    "institute": "institute.InstitutePage",
}


def reserved_slug_error(slug: str, parent: Page | None, page: Page | None = None) -> str | None:
    """FR-013: top-level slugs (children of a HomePage) must not shadow app routes."""
    slug = slug.lower()
    if parent is not None and parent.specific_class._meta.label == "institute.InstitutePage":
        return _institute_child_error(slug, page)
    if parent is None or not isinstance(parent.specific, HomePage) or slug not in RESERVED_SLUGS:
        return None
    if page is not None and RESERVED_SLUG_OWNERS.get(slug) == page._meta.label:
        return None
    return f"“{slug}” is reserved for a section of the website. Choose another slug."


def _institute_child_error(slug: str, page: Page | None) -> str | None:
    """Pages under the Shreeji Tutorials page share `/institute/…` with the institute service (slice
    026c US4): its words and its institutes' addresses are not free, except the gallery's own."""
    from setu.addresses import name_taken

    if (
        slug == "gallery"
        and page is not None
        and page._meta.label == "institute.InstituteGalleryPage"
    ):
        return None
    if not name_taken(slug):
        return None
    return f"“{slug}” is used by Shreeji Tutorials under /institute. Choose another slug."


class CmsPageForm(SlugFromTitleMixin, WagtailAdminPageForm):
    def slug_is_free(self, slug: str) -> bool:
        parent = self.parent_page if self.instance.pk is None else self.instance.get_parent()
        return super().slug_is_free(slug) and not reserved_slug_error(slug, parent, self.instance)

    def clean(self) -> dict[str, Any]:
        cleaned = super().clean()
        error = reserved_slug_error(cleaned.get("slug") or "", self.parent_page, self.instance)
        if error:
            self.add_error("slug", error)
        return cleaned


class StandardPageForm(CmsPageForm):
    """A new standard page can start from a template (slice 018c, research R1): create only."""

    start_from = forms.ChoiceField(
        choices=starters.CHOICES,
        required=False,
        label="Start from",
        help_text="Fills an empty page with a starting layout you can change freely",
    )

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if self.instance.pk:  # templates only when creating
            self.fields.pop("start_from", None)

    def save(self, commit: bool = True) -> Any:
        page = super().save(commit=False)
        template = self.cleaned_data.get("start_from") or ""
        if template and not page.body:
            language = self.parent_page.locale.language_code if self.parent_page else "en"
            page.body = starters.body(template, language)
        if commit:
            page.save()
        return page


class BasePage(HeadlessPreviewMixin, Page):
    body = StreamField(PageBodyBlock(), blank=True)
    social_image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Shown when the page is shared (cropped to 1200 by 630)",
    )
    noindex = models.BooleanField(default=False, verbose_name="Hide from search engines")

    base_form_class = CmsPageForm
    content_panels = [*Page.content_panels, FieldPanel("body")]
    promote_panels = [
        *Page.promote_panels,
        MultiFieldPanel(
            [FieldPanel("social_image"), FieldPanel("noindex")], heading="Sharing & indexing"
        ),
    ]

    class Meta:
        abstract = True

    def get_preview_url(self, request: HttpRequest, token: str) -> str:
        """Relative, locale-prefixed preview route on the website (research R6)."""
        language = self.locale.language_code if self.locale_id else DEFAULT_LANGUAGE
        prefix = "" if language == DEFAULT_LANGUAGE else f"/{language}"
        query = urlencode({"content_type": self.get_content_type_str(), "token": token})
        return f"{prefix}/cms-preview?{query}"

    def clean(self) -> None:
        super().clean()
        parent = self.get_parent() if self.pk and self.depth else None
        error = reserved_slug_error(self.slug or "", parent, self)
        if error:
            raise ValidationError({"slug": error})


class HomePage(BasePage):
    page_description = "The home page of one language: the first page visitors see."
    parent_page_types = ["wagtailcore.Page"]
    subpage_types = [
        "cms.StandardPage",
        "cms.LegalPage",
        "courses.CoursesIndexPage",
        "qa.AnswersIndexPage",
        "donations.DonatePage",
        "institute.InstitutePage",
        "blog.BlogIndexPage",
    ]
    max_count = len(LANGUAGES)  # one per language

    class Meta:
        verbose_name = "Home page"

    def clean(self) -> None:
        super().clean()
        others = HomePage.objects.filter(locale_id=self.locale_id).exclude(pk=self.pk)
        if self.locale_id and others.exists():
            raise ValidationError("There is already a home page in this language.")


class StandardPage(BasePage):
    page_description = "A free page built from blocks: About, Contact, a landing page."
    parent_page_types = ["cms.HomePage", "cms.StandardPage"]
    subpage_types = ["cms.StandardPage", "cms.LegalPage"]
    base_form_class = StandardPageForm
    content_panels = [
        *Page.content_panels,
        FieldPanel("start_from"),  # form-only, on create (StandardPageForm)
        FieldPanel("body"),
    ]

    class Meta:
        verbose_name = "Standard page"


class LegalPage(BasePage):
    page_description = "Terms, privacy and other policies, with a version and a last-updated date."
    version = models.CharField(
        max_length=20,
        help_text=(
            "Shown on the page. Keep LEGAL_TERMS_VERSION / LEGAL_PRIVACY_VERSION (consent) in sync."
        ),
    )
    last_updated = models.DateField(default=timezone.localdate)

    parent_page_types = ["cms.HomePage", "cms.StandardPage"]
    subpage_types: list[str] = []
    content_panels = [
        *Page.content_panels,
        MultiFieldPanel([FieldPanel("version"), FieldPanel("last_updated")], heading="Version"),
        FieldPanel("body"),
    ]

    class Meta:
        verbose_name = "Legal page"


# ── Snippets (translatable) ────────────────────────────────────────────────────────────────


class Testimonial(TranslatableMixin, models.Model):
    quote = models.TextField(max_length=600)
    name = models.CharField(max_length=80)
    role = models.CharField(max_length=120, blank=True)
    photo = models.ForeignKey(
        "wagtailimages.Image", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    panels = [FieldPanel("quote"), FieldPanel("name"), FieldPanel("role"), FieldPanel("photo")]

    class Meta(TranslatableMixin.Meta):
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.name}: {self.quote[:40]}"


class NavigationMenu(TranslatableMixin, models.Model):
    class Key(models.TextChoices):
        HEADER = "header", "Header"

    key = models.CharField(max_length=20, choices=Key.choices, default=Key.HEADER)
    items = StreamField(
        [("link", LinkBlock(optional=False))],
        blank=True,
        max_num=6,
        help_text="Up to 6 links, in order",
    )

    panels = [FieldPanel("key"), FieldPanel("items")]

    class Meta(TranslatableMixin.Meta):
        verbose_name = "Navigation menu"
        constraints = [
            models.UniqueConstraint(fields=["key", "locale"], name="cms_navmenu_key_locale")
        ]

    def __str__(self) -> str:
        return f"{self.get_key_display()} ({self.locale})"


class FooterColumnBlock(blocks.StructBlock):
    title = blocks.CharBlock(max_length=60)
    links = blocks.ListBlock(LinkBlock(optional=False), max_num=8)


class Footer(TranslatableMixin, models.Model):
    about = models.TextField(max_length=300, blank=True)
    columns = StreamField([("column", FooterColumnBlock())], blank=True, max_num=3)
    copyright = models.CharField(
        max_length=120, blank=True, help_text="“{year}” is replaced by the year"
    )

    panels = [FieldPanel("about"), FieldPanel("columns"), FieldPanel("copyright")]

    class Meta(TranslatableMixin.Meta):
        constraints = [models.UniqueConstraint(fields=["locale"], name="cms_footer_locale")]

    def __str__(self) -> str:
        return f"Footer ({self.locale})"


class Announcement(TranslatableMixin, models.Model):
    class Level(models.TextChoices):
        INFO = "info", "Info"
        SUCCESS = "success", "Success"
        URGENT = "urgent", "Urgent"

    message = models.CharField(max_length=200)
    link_label = models.CharField(max_length=60, blank=True)
    link_page = models.ForeignKey(
        "wagtailcore.Page", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    link_url = models.CharField(max_length=500, blank=True, help_text="/path or https://…")
    level = models.CharField(max_length=10, choices=Level.choices, default=Level.INFO)
    starts_at = models.DateTimeField(default=timezone.now)
    ends_at = models.DateTimeField()
    dismissible = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    panels = [
        FieldPanel("message"),
        MultiFieldPanel(
            [FieldPanel("link_label"), FieldPanel("link_page"), FieldPanel("link_url")],
            heading="Link (optional)",
        ),
        FieldPanel("level"),
        MultiFieldPanel([FieldPanel("starts_at"), FieldPanel("ends_at")], heading="Show between"),
        FieldPanel("dismissible"),
    ]

    class Meta(TranslatableMixin.Meta):
        ordering = ["-starts_at"]

    def __str__(self) -> str:
        return self.message[:60]

    def clean(self) -> None:
        super().clean()
        if self.ends_at and self.starts_at and self.ends_at <= self.starts_at:
            raise ValidationError({"ends_at": "The end must be after the start."})
        if self.link_page_id and self.link_url:
            raise ValidationError({"link_url": "Choose a page or enter a URL, not both."})
        if (self.link_page_id or self.link_url) and not self.link_label:
            raise ValidationError({"link_label": "A link needs a label."})

    def is_active(self, at: Any = None) -> bool:
        at = at or timezone.now()
        return bool(self.starts_at <= at < self.ends_at)

    @property
    def dismiss_key(self) -> str:
        """Changes whenever the announcement is edited, so a new version shows again (FR-015)."""
        return f"{self.translation_key}:{int(self.updated_at.timestamp())}"

    def link(self) -> dict[str, Any] | None:
        return link_payload(self.link_label, self.link_page, self.link_url)


# ── Settings (not translated) ──────────────────────────────────────────────────────────────

upi_validator = RegexValidator(r"^[\w.\-]{2,256}@[a-zA-Z]{2,64}$", "Enter a UPI ID like name@bank.")
# Some UPI apps reject a payment note with other characters (009 data-model).
upi_note_validator = RegexValidator(
    r"^[A-Za-z0-9 .,\-]*$", "Use only English letters, digits, spaces and . , -"
)
UPI_NOTE_DEFAULT = "Donation to Malay Online Classes"
whatsapp_validator = RegexValidator(
    r"^\d{8,15}$", "Digits only, with country code (e.g. 919876543210)."
)


@register_setting(icon="cog")
class SiteSettings(BaseGenericSetting):
    contact_email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    whatsapp = models.CharField(max_length=15, blank=True, validators=[whatsapp_validator])
    address = models.TextField(max_length=300, blank=True)
    facebook_url = models.URLField(blank=True)
    youtube_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    upi_vpa = models.CharField("UPI ID", max_length=320, blank=True, validators=[upi_validator])
    upi_payee_name = models.CharField(
        "UPI payee name",
        max_length=60,
        blank=True,
        help_text="Shown in the UPI app as who is being paid. Empty: “Malay Online Classes”.",
    )
    upi_note = models.CharField(
        "UPI payment note",
        max_length=50,
        blank=True,
        default=UPI_NOTE_DEFAULT,
        validators=[upi_note_validator],
    )
    upi_prefill_amounts = models.BooleanField(
        "Prefill amounts in payment links",
        default=False,
        help_text=(
            "Only for a business (merchant) UPI ID. Many UPI apps block links with an amount to a "
            "personal UPI ID; when off, suggested amounts are shown as hints."
        ),
    )
    like_threshold = models.PositiveSmallIntegerField(
        default=25,
        validators=[MinValueValidator(1)],
        help_text="Likes needed before a public like count is shown",
    )
    premoderate_new_accounts = models.BooleanField(
        "Review comments from new accounts",
        default=False,
        help_text="Comments from accounts under 24 hours old wait for a moderator",
    )
    blocked_words = models.TextField(
        "Profanity list",
        blank=True,
        default=starter_words,
        help_text=(
            "One word or phrase per line, in English, Devanagari or romanised Hindi. Comments "
            "containing one wait for a moderator. Lines starting with # are ignored."
        ),
    )

    panels = [
        MultiFieldPanel(
            [
                FieldPanel("contact_email"),
                FieldPanel("phone"),
                FieldPanel("whatsapp"),
                FieldPanel("address"),
            ],
            heading="Contact",
        ),
        MultiFieldPanel(
            [FieldPanel("facebook_url"), FieldPanel("youtube_url"), FieldPanel("instagram_url")],
            heading="Social",
        ),
        MultiFieldPanel(
            [
                FieldPanel("upi_vpa"),
                FieldPanel("upi_payee_name"),
                FieldPanel("upi_note"),
                FieldPanel("upi_prefill_amounts"),
            ],
            heading="Donations (UPI)",
        ),
        MultiFieldPanel(
            [
                FieldPanel("like_threshold"),
                FieldPanel("premoderate_new_accounts"),
                FieldPanel("blocked_words"),
            ],
            heading="Likes and comments",
        ),
    ]

    class Meta:
        verbose_name = "Site settings"


# ── Slice 018a: saved blocks #39 (data-model.md, research R1-R3) ─────────────────────────

SAVED_PREVIEW_CACHE_PREFIX = "cms:saved-preview:"


class SavedBlock(
    WorkflowMixin,
    DraftStateMixin,
    LockableMixin,
    RevisionMixin,
    PreviewableMixin,
    TranslatableMixin,
    models.Model,
):
    """One composed block (a CTA, a banner, a promo) that pages place with a chooser.

    Edited once, reviewed like a page ("Review before publishing"), translated with
    wagtail-localize; pages show its live version in the reader's language (cms.blocks.saved).
    """

    name = models.CharField(max_length=120, help_text="Editors find it by this name.")
    purpose = models.TextField(
        max_length=300, blank=True, help_text="Where it is meant to go, for other editors."
    )
    content = StreamField(SavedContentBlock(), min_num=1, max_num=1)

    override_translatable_fields = [SynchronizedField("purpose")]

    panels = [FieldPanel("name"), FieldPanel("purpose"), FieldPanel("content")]

    class Meta(TranslatableMixin.Meta):
        verbose_name = "Saved block"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

    def serve_preview(self, request: HttpRequest, mode_name: str) -> HttpResponse:
        """Hand the form's block to the website's preview route under a short-lived token."""
        token = secrets.token_urlsafe(24)
        language = self.locale.language_code if self.locale_id else DEFAULT_LANGUAGE
        cache.set(
            f"{SAVED_PREVIEW_CACHE_PREFIX}{token}",
            {"language": language, "name": self.name, "content": list(self.content.raw_data)},
            settings.CMS_PREVIEW_MAX_AGE,
        )
        prefix = "" if language == DEFAULT_LANGUAGE else f"/{language}"
        return HttpResponseRedirect(
            f"{prefix}/cms-preview/saved-block?{urlencode({'token': token})}"
        )
