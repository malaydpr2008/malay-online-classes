"""OpenAPI shapes of the CMS API (contracts/cms-api.md). Payloads are built in cms/api.py."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from accounts.models import User
from donations.serializers import UpiPayloadSerializer

from .schema import PAGE_BODY_COMPONENT

LANGUAGES_CHOICES = User.Language.choices  # one `LanguageEnum` in the schema
PAGE_TYPE_CHOICES = ["home", "standard", "legal", "donate", "institute", "institute_gallery"]


@extend_schema_field(
    {"type": "array", "items": {"$ref": f"#/components/schemas/{PAGE_BODY_COMPONENT}"}}
)
class PageBodyField(serializers.JSONField):
    pass


@extend_schema_field({"type": "array", "items": {"$ref": "#/components/schemas/LessonBodyBlock"}})
class LessonBodyField(serializers.JSONField):
    pass


@extend_schema_field({"type": "array", "items": {"$ref": "#/components/schemas/CourseAboutBlock"}})
class CourseAboutField(serializers.JSONField):
    pass


@extend_schema_field({"type": "array", "items": {"$ref": "#/components/schemas/ArticleBodyBlock"}})
class ArticleBodyField(serializers.JSONField):
    pass


@extend_schema_field({"$ref": "#/components/schemas/Image"})
class ImageField(serializers.JSONField):
    pass


@extend_schema_field({"$ref": "#/components/schemas/Link"})
class LinkField(serializers.JSONField):
    pass


@extend_schema_field({"oneOf": [{"$ref": "#/components/schemas/Link"}, {"type": "null"}]})
class NullableLinkField(serializers.JSONField):
    pass


@extend_schema_field({"oneOf": [{"$ref": "#/components/schemas/Image"}, {"type": "null"}]})
class NullableImageField(serializers.JSONField):
    pass


class LocaleQuerySerializer(serializers.Serializer):
    locale = serializers.ChoiceField(choices=LANGUAGES_CHOICES, default="en")


class ResolveQuerySerializer(LocaleQuerySerializer):
    path = serializers.CharField(max_length=500, help_text="Canonical path, e.g. / or /about")


class PreviewQuerySerializer(serializers.Serializer):
    content_type = serializers.CharField(
        max_length=100, help_text="app_label.model, e.g. cms.homepage"
    )
    token = serializers.CharField(max_length=255)


class SavedBlockPreviewQuerySerializer(serializers.Serializer):
    token = serializers.CharField(max_length=255)


class SavedBlockPreviewSerializer(serializers.Serializer):
    """A saved block from the admin's preview (slice 018a, contracts/api.md)."""

    language = serializers.ChoiceField(choices=LANGUAGES_CHOICES)
    name = serializers.CharField()
    body = PageBodyField(help_text="The previewed block, as a one-item stream")


class SeoSerializer(serializers.Serializer):
    title = serializers.CharField()
    description = serializers.CharField(allow_blank=True)
    noindex = serializers.BooleanField()
    image = NullableImageField()


class TranslationLinkSerializer(serializers.Serializer):
    locale = serializers.ChoiceField(choices=LANGUAGES_CHOICES)
    path = serializers.CharField()


class LegalInfoSerializer(serializers.Serializer):
    version = serializers.CharField()
    last_updated = serializers.DateField()


class HoursSerializer(serializers.Serializer):
    opens = serializers.CharField(help_text="24 h, Indian time (e.g. 10:00)")
    closes = serializers.CharField(help_text="24 h, Indian time (e.g. 20:00)")
    days = serializers.ListField(
        child=serializers.IntegerField(min_value=1, max_value=7),
        help_text="ISO weekdays (Monday = 1), ascending; empty when not set",
    )


class PartnerInstituteSerializer(serializers.Serializer):
    """The partner institute's contact (slice 016), apart from the site's own (`settings`)."""

    name = serializers.CharField()
    address = serializers.CharField(allow_blank=True)
    phone = serializers.CharField(allow_blank=True)
    whatsapp_href = serializers.CharField(
        allow_null=True, help_text="wa.me link with the message in this language"
    )
    tel_href = serializers.CharField(allow_null=True, help_text="tel: link; null without a phone")
    directions_href = serializers.CharField(
        allow_null=True,
        help_text="The map link, else a Google Maps search for the address; null without both",
    )
    hours = HoursSerializer(allow_null=True, help_text="Null unless both times are set")


class CmsPageSerializer(serializers.Serializer):
    page_id = serializers.IntegerField(
        help_text="The Wagtail id of the page version shown (018b: Edit this page)"
    )
    id = serializers.IntegerField()
    page_type = serializers.ChoiceField(choices=PAGE_TYPE_CHOICES)
    title = serializers.CharField()
    path = serializers.CharField()
    locale = serializers.ChoiceField(choices=LANGUAGES_CHOICES, help_text="The requested language")
    content_locale = serializers.ChoiceField(
        choices=LANGUAGES_CHOICES, help_text="The language of the content"
    )
    fallback = serializers.BooleanField(help_text="True when the requested translation is missing")
    seo = SeoSerializer()
    translations = TranslationLinkSerializer(many=True)
    legal = LegalInfoSerializer(allow_null=True)
    last_published_at = serializers.DateTimeField(allow_null=True)
    body = PageBodyField()
    institute = PartnerInstituteSerializer(
        allow_null=True, help_text="Institute pages only (slice 017); null elsewhere"
    )


class PagePathSerializer(serializers.Serializer):
    path = serializers.CharField()
    page_type = serializers.ChoiceField(choices=PAGE_TYPE_CHOICES)
    locales = serializers.ListField(child=serializers.ChoiceField(choices=LANGUAGES_CHOICES))
    last_published_at = serializers.DateTimeField(allow_null=True)


class SocialLinksSerializer(serializers.Serializer):
    facebook = serializers.CharField(allow_blank=True)
    youtube = serializers.CharField(allow_blank=True)
    instagram = serializers.CharField(allow_blank=True)


class SiteSettingsSerializer(serializers.Serializer):
    contact_email = serializers.CharField(allow_blank=True)
    phone = serializers.CharField(allow_blank=True)
    whatsapp = serializers.CharField(allow_blank=True)
    address = serializers.CharField(allow_blank=True)
    social = SocialLinksSerializer()
    upi_vpa = serializers.CharField(allow_blank=True)
    upi = UpiPayloadSerializer(allow_null=True, help_text="Null when no UPI ID is set (slice 009)")


class FooterColumnSerializer(serializers.Serializer):
    title = serializers.CharField()
    links = serializers.ListField(child=LinkField())


class FooterSerializer(serializers.Serializer):
    about = serializers.CharField(allow_blank=True)
    columns = FooterColumnSerializer(many=True)
    copyright = serializers.CharField(allow_blank=True)


class AnnouncementSerializer(serializers.Serializer):
    id = serializers.CharField(help_text="Dismissal key; changes when the announcement is edited")
    message = serializers.CharField()
    link = NullableLinkField()
    level = serializers.ChoiceField(choices=["info", "success", "urgent"])
    dismissible = serializers.BooleanField()
    ends_at = serializers.DateTimeField()


class SiteCardsSerializer(serializers.Serializer):
    """Preview images (1200x630 cards) for home and the listing routes (slice 008)."""

    home = ImageField()
    courses = ImageField()
    paths = ImageField()
    answers = ImageField()


class SiteSectionsSerializer(serializers.Serializer):
    """True when the section has something public (slice 026b): the menus leave empty ones out."""

    courses = serializers.BooleanField()
    paths = serializers.BooleanField()
    answers = serializers.BooleanField()
    blog = serializers.BooleanField()


class SiteChromeSerializer(serializers.Serializer):
    settings = SiteSettingsSerializer()
    navigation = serializers.ListField(child=LinkField())
    footer = FooterSerializer(allow_null=True)
    announcement = AnnouncementSerializer(allow_null=True)
    cards = SiteCardsSerializer()
    institute = PartnerInstituteSerializer(
        allow_null=True, help_text="Null when no partner institute is recorded"
    )
    sections = SiteSectionsSerializer()
