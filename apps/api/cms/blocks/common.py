"""Shared sub-blocks (contracts/blocks.md): options, links, images, calls to action, rich text.

Blocks whose API representation differs from their children declare `api_schema()`; every block
class with `api_component` becomes a named OpenAPI component (cms/schema.py).
"""

from __future__ import annotations

import logging
from typing import Any, ClassVar

from django.core.exceptions import ValidationError
from django.core.validators import validate_slug
from django.utils.translation import gettext_lazy as _
from wagtail import blocks
from wagtail.blocks import StructBlockValidationError
from wagtail.images.blocks import ImageChooserBlock

from ..paths import DEFAULT_LANGUAGE, canonical_path
from ..richtext import render_rich_text

logger = logging.getLogger(__name__)

THEMES = [
    ("default", "Default"),
    ("muted", "Muted"),
    ("brand", "Brand (navy)"),
    ("accent", "Accent (saffron tint)"),
    ("dark", "Dark"),
    ("gradient", "Gradient"),
]
SPACING = [
    ("none", "None"),
    ("sm", "Small"),
    ("md", "Medium"),
    ("lg", "Large"),
    ("xl", "Extra large"),
]
WIDTHS = [
    ("narrow", "Narrow (prose)"),
    ("default", "Default"),
    ("wide", "Wide"),
    ("full-bleed", "Full bleed"),
]
VISIBLE_ON = [("all", "All devices"), ("desktop", "Desktop only"), ("mobile", "Mobile only")]
DEFAULT_WIDTHS = (480, 800, 1200, 1600)

Schema = dict[str, Any]


def ref(name: str) -> Schema:
    return {"$ref": f"#/components/schemas/{name}"}


def nullable(schema: Schema) -> Schema:
    return {"oneOf": [schema, {"type": "null"}]}


class CommonOptionsBlock(blocks.StructBlock):
    """Shared options of every library block (FR-009)."""

    api_component = "CommonOptions"

    theme = blocks.ChoiceBlock(choices=THEMES, default="default")
    spacing = blocks.ChoiceBlock(choices=SPACING, default="md")
    width = blocks.ChoiceBlock(choices=WIDTHS, default="default")
    anchor_id = blocks.CharBlock(
        required=False,
        default="",
        max_length=50,
        validators=[validate_slug],
        help_text="For in-page links (#id)",
    )
    visible_on = blocks.ChoiceBlock(choices=VISIBLE_ON, default="all")

    class Meta:
        label = "Options"
        collapsed = True


class SafeRichTextBlock(blocks.RichTextBlock):
    """Rich text whose API value is sanitised HTML with locale-aware internal links."""

    def get_api_representation(self, value: Any, context: Any = None) -> str:
        return render_rich_text(value.source if value else "")


def _validate_href(value: str) -> None:
    if value and not value.startswith(("/", "https://", "http://", "mailto:", "tel:")):
        raise ValidationError(_("Use a path like /courses or a full URL (https://…)."))


class LinkBlock(blocks.StructBlock):
    """A label plus exactly one target: a CMS page, a URL/path, or the partner institute's WhatsApp
    or phone.

    Empty = no link (if optional). The WhatsApp and call targets come from the "Partner institute"
    record in the request language (slice 016 research R3, slice 017 research R2).
    """

    api_component = "Link"

    label = blocks.CharBlock(required=False, default="", max_length=80)
    page = blocks.PageChooserBlock(required=False)
    url = blocks.CharBlock(
        required=False,
        default="",
        max_length=500,
        validators=[_validate_href],
        help_text="/path or https://…",
    )
    whatsapp = blocks.BooleanBlock(
        required=False,
        label="WhatsApp chat with the partner institute",
        help_text="Opens WhatsApp with the number and message from Settings → Partner institute",
    )
    call = blocks.BooleanBlock(
        required=False,
        label="Call the partner institute",
        help_text="Calls the phone number from Settings → Partner institute",
    )

    class Meta:
        label = "Link"
        form_classname = "moc-link"

    def __init__(self, *args: Any, optional: bool = True, **kwargs: Any) -> None:
        self.optional = optional
        super().__init__(*args, **kwargs)

    def clean(self, value: Any) -> Any:
        value = super().clean(value)
        targets = [
            bool(value.get("page")),
            bool(value.get("url")),
            bool(value.get("whatsapp")),
            bool(value.get("call")),
        ]
        empty = not (value.get("label") or any(targets))
        if empty and self.optional:
            return value
        errors: dict[str, ValidationError] = {}
        if not value.get("label"):
            errors["label"] = ValidationError(_("A link needs a label."))
        if sum(targets) != 1:
            errors["url"] = ValidationError(
                _("Choose a page, enter a URL, or tick WhatsApp or Call (exactly one).")
            )
        if errors:
            raise StructBlockValidationError(block_errors=errors)
        return value

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any] | None:
        return link_payload(
            value.get("label"),
            value.get("page"),
            value.get("url"),
            bool(value.get("whatsapp")),
            call=bool(value.get("call")),
        )

    @classmethod
    def api_schema(cls, components: dict[str, Schema]) -> Schema:
        return {
            "type": "object",
            "properties": {
                "label": {"type": "string"},
                "href": {"type": "string"},
                "external": {"type": "boolean"},
            },
            "required": ["label", "href", "external"],
        }


def link_payload(
    label: str | None, page: Any, url: str | None, whatsapp: bool = False, *, call: bool = False
) -> dict[str, Any] | None:
    """The API's Link shape; internal hrefs are canonical paths without the locale prefix."""
    if not label:
        return None
    if whatsapp or call:
        from django.utils.translation import get_language

        from institute.api import partner, tel_href, whatsapp_href

        record = partner(get_language() or DEFAULT_LANGUAGE)
        href = whatsapp_href(record) if whatsapp else tel_href(record)
        return {"label": label, "href": href, "external": whatsapp} if href else None
    if page is not None:
        if not page.live:
            return None
        path = canonical_path(page)
        return {"label": label, "href": path, "external": False} if path else None
    if url:
        return {"label": label, "href": url, "external": not url.startswith("/")}
    return None


def image_payload(
    image: Any, alt: str, widths: tuple[int, ...] = DEFAULT_WIDTHS
) -> dict[str, Any] | None:
    """`<picture>` data from Wagtail renditions (research R13). None if the file is missing."""
    if image is None:
        return None
    try:
        max_w = image.width
        sizes = sorted({w for w in widths if w < max_w} | {min(max_w, widths[-1])})
        fallback_w = min(sizes, key=lambda w: abs(w - 800))
        specs = {f"width-{w}|format-{fmt}": (fmt, w) for fmt in ("avif", "webp") for w in sizes}
        fallback_spec = f"width-{fallback_w}"
        renditions = image.get_renditions(*specs, fallback_spec)
    except Exception:  # missing/corrupt source file: render without the image (spec edge case)
        logger.warning(
            "cms: renditions failed for image %s", getattr(image, "pk", "?"), exc_info=True
        )
        return None
    sources = []
    for fmt in ("avif", "webp"):
        srcset = ", ".join(
            f"{renditions[spec].url} {renditions[spec].width}w"
            for spec, (f, _w) in specs.items()
            if f == fmt
        )
        sources.append({"type": f"image/{fmt}", "srcset": srcset})
    fallback = renditions[fallback_spec]
    return {
        "src": fallback.url,
        "width": fallback.width,
        "height": fallback.height,
        "alt": alt,
        "sources": sources,
    }


IMAGE_SCHEMA: Schema = {
    "type": "object",
    "properties": {
        "src": {"type": "string"},
        "width": {"type": "integer"},
        "height": {"type": "integer"},
        "alt": {"type": "string", "description": "Empty for decorative images"},
        "sources": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"type": {"type": "string"}, "srcset": {"type": "string"}},
                "required": ["type", "srcset"],
            },
        },
    },
    "required": ["src", "width", "height", "alt", "sources"],
}


class ImageBlock(blocks.StructBlock):
    """An image with required alt text unless marked decorative (FR-010)."""

    api_component = "Image"

    image = ImageChooserBlock(required=False)
    alt = blocks.CharBlock(
        required=False,
        default="",
        max_length=200,
        help_text="Describe the image for screen readers",
    )
    decorative = blocks.BooleanBlock(
        required=False, help_text="Purely decorative: no alt text needed"
    )

    class Meta:
        label = "Image"

    def __init__(
        self,
        *args: Any,
        optional: bool = False,
        widths: tuple[int, ...] = DEFAULT_WIDTHS,
        **kwargs: Any,
    ) -> None:
        self.optional = optional
        self.widths = tuple(widths)
        super().__init__(*args, **kwargs)

    def clean(self, value: Any) -> Any:
        value = super().clean(value)
        if not value.get("image"):
            if self.optional:
                return value
            raise StructBlockValidationError(
                block_errors={"image": ValidationError(_("Choose an image."))}
            )
        if not value.get("decorative") and not (value.get("alt") or "").strip():
            raise StructBlockValidationError(
                block_errors={
                    "alt": ValidationError(
                        _("Add alt text, or tick “decorative” if the image adds no information.")
                    )
                }
            )
        return value

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any] | None:
        alt = "" if value.get("decorative") else (value.get("alt") or "")
        return image_payload(value.get("image"), alt, self.widths)

    @classmethod
    def api_schema(cls, components: dict[str, Schema]) -> Schema:
        return IMAGE_SCHEMA


# Button choices (slice 018a, research R8). The web maps each icon name to its component
# (`blocks/icons.ts` BUTTON_ICONS; a test keeps both lists equal). Arrows sit after the label.
BUTTON_STYLES = [
    ("solid", "Solid (saffron)"),
    ("outline", "Outline"),
    ("ghost", "Ghost (text, tinted on hover)"),
    ("link", "Link (underlined text)"),
]
BUTTON_SIZES = [("sm", "Small"), ("md", "Medium"), ("lg", "Large")]
SIZE_HELP = "Small suits dense rows on wide screens; use medium or large on phones."
BUTTON_ICONS = [
    ("arrow-right", "Arrow"),
    ("external-link", "External link"),
    ("download", "Download"),
    ("play", "Play"),
    ("whatsapp", "WhatsApp"),
    ("phone", "Phone"),
    ("mail", "Email"),
    ("map-pin", "Map pin"),
    ("calendar", "Calendar"),
    ("heart", "Heart"),
    ("book-open", "Book"),
]
# Buttons saved before slice 018a: "primary" and "secondary" keep today's look when read.
LEGACY_BUTTON_STYLES = {"primary": ("solid", "arrow-right"), "secondary": ("outline", "")}
# the two looks seeds and content helpers write: solid with an arrow, and outline (both large)
SOLID: dict[str, str] = {"style": "solid", "size": "lg", "icon": "arrow-right"}
OUTLINE: dict[str, str] = {"style": "outline", "size": "lg", "icon": ""}


class CtaBlock(blocks.StructBlock):
    """A button: a link plus style, size and an optional icon from fixed lists (FR-017, FR-018)."""

    api_component = "Cta"

    link = LinkBlock()
    style = blocks.ChoiceBlock(choices=BUTTON_STYLES, default="solid")
    size = blocks.ChoiceBlock(
        choices=BUTTON_SIZES,
        default="lg",
        help_text=SIZE_HELP,
    )
    icon = blocks.ChoiceBlock(choices=BUTTON_ICONS, required=False, default="")

    class Meta:
        label = "Button"

    def __init__(
        self, *args: Any, optional: bool = True, legacy_size: str = "lg", **kwargs: Any
    ) -> None:
        self.optional = optional
        # the size buttons of this placement had before sizes were a choice (image + text: medium)
        self.legacy_size = legacy_size
        super().__init__(*args, **kwargs)
        if legacy_size != "lg":  # new buttons there start at the same size as the old ones
            size = blocks.ChoiceBlock(
                choices=BUTTON_SIZES,
                default=legacy_size,
                help_text=SIZE_HELP,
            )
            size.set_name("size")
            self.child_blocks["size"] = size

    def _upgrade(self, value: Any) -> Any:
        if isinstance(value, dict) and value.get("style") in LEGACY_BUTTON_STYLES:
            style, icon = LEGACY_BUTTON_STYLES[value["style"]]
            return {**value, "style": style, "size": self.legacy_size, "icon": icon}
        return value

    def to_python(self, value: Any) -> Any:
        return super().to_python(self._upgrade(value))

    def bulk_to_python(self, values: Any) -> Any:
        return super().bulk_to_python([self._upgrade(value) for value in values])

    def clean(self, value: Any) -> Any:
        value = super().clean(value)
        link = value.get("link") or {}
        if not self.optional and not (link.get("label") or link.get("page") or link.get("url")):
            raise StructBlockValidationError(
                block_errors={"link": ValidationError(_("Add the button's link."))}
            )
        return value

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any] | None:
        link = self.child_blocks["link"].get_api_representation(value.get("link"), context)
        if not link:
            return None
        return {
            "link": link,
            "style": value.get("style") or "solid",
            "size": value.get("size") or self.legacy_size,
            "icon": value.get("icon") or None,
        }

    @classmethod
    def api_schema(cls, components: dict[str, Schema]) -> Schema:
        return {
            "type": "object",
            "properties": {
                "link": ref("Link"),
                "style": {"type": "string", "enum": [key for key, _label in BUTTON_STYLES]},
                "size": {"type": "string", "enum": [key for key, _label in BUTTON_SIZES]},
                "icon": nullable({"type": "string", "enum": [key for key, _label in BUTTON_ICONS]}),
            },
            "required": ["link", "style", "size", "icon"],
        }


CARD_STYLES = [
    ("elevated", "Elevated (border and soft shadow, the standard look)"),
    ("outlined", "Outlined (border, no shadow)"),
    ("plain", "Plain (no border, on the band)"),
]


def card_style_block() -> blocks.ChoiceBlock:
    """A grid block's card style (FR-021); content stored before slice 018a reads as elevated."""
    return blocks.ChoiceBlock(choices=CARD_STYLES, default="elevated", label="Card style")


class LibraryBlock(blocks.StructBlock):
    """Base of every library block: the shared `options` child, last in the editor (FR-009)."""

    api_component: ClassVar[str] = ""
    # fields whose API value differs from the generic mapping (cms/schema.py merges these)
    api_fields: ClassVar[dict[str, Schema]] = {}

    options = CommonOptionsBlock()

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.child_blocks["options"] = self.child_blocks.pop("options")
