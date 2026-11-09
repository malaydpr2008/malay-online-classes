"""#30 Logo / partner strip (slice 009, research R12): greyscale, colour on hover or focus (CSS)."""

from __future__ import annotations

from typing import Any

from django.core.exceptions import ValidationError
from wagtail import blocks
from wagtail.blocks import StructBlockValidationError
from wagtail.images.blocks import ImageChooserBlock

from .common import LibraryBlock, image_payload, ref

LOGO_WIDTHS = (160, 320)
LOGO_SCHEMA = {
    "type": "object",
    "properties": {"image": ref("Image"), "alt": {"type": "string"}, "url": {"type": "string"}},
    "required": ["image", "alt", "url"],
}


class LogoBlock(blocks.StructBlock):
    image = ImageChooserBlock()
    alt = blocks.CharBlock(max_length=120, help_text="The partner's name, for screen readers")
    url = blocks.URLBlock(required=False, default="", help_text="Optional: the partner's website")

    class Meta:
        label = "Logo"

    def clean(self, value: Any) -> Any:
        value = super().clean(value)
        if not (value.get("alt") or "").strip():
            raise StructBlockValidationError(
                block_errors={"alt": ValidationError("Add the partner's name as alt text.")}
            )
        return value


class LogoStripBlock(LibraryBlock):
    api_component = "LogoStripBlock"
    api_fields = {"logos": {"type": "array", "items": LOGO_SCHEMA}}

    heading = blocks.CharBlock(required=False, default="", max_length=120)
    logos = blocks.ListBlock(LogoBlock(), min_num=2, max_num=24)

    class Meta:
        icon = "image"
        label = "Logo / partner strip"

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any]:
        data = super().get_api_representation(value, context)
        logos = []
        for logo in value.get("logos") or []:
            alt = logo.get("alt") or ""
            image = image_payload(logo.get("image"), alt, LOGO_WIDTHS)
            if image is not None:  # missing file: skip the logo rather than show a broken one
                logos.append({"image": image, "alt": alt, "url": logo.get("url") or ""})
        data["logos"] = logos
        return data
