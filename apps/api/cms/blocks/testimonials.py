from __future__ import annotations

from typing import Any

from django.utils import translation
from wagtail import blocks
from wagtail.snippets.blocks import SnippetChooserBlock

from ..paths import DEFAULT_LANGUAGE
from .common import IMAGE_SCHEMA, LibraryBlock, card_style_block, image_payload, nullable

TESTIMONIAL_SCHEMA = {
    "type": "object",
    "properties": {
        "quote": {"type": "string"},
        "name": {"type": "string"},
        "role": {"type": "string"},
        "photo": nullable(IMAGE_SCHEMA),
    },
    "required": ["quote", "name", "role", "photo"],
}


def testimonial_payload(item: Any) -> dict[str, Any]:
    return {
        "quote": item.quote,
        "name": item.name,
        "role": item.role,
        # the person's name is the photo's alt text (it adds nothing else)
        "photo": image_payload(item.photo, item.name, (160, 320)) if item.photo else None,
    }


class TestimonialsBlock(LibraryBlock):
    """#10 Testimonials — reusable, translatable items: the latest N, or a manual selection."""

    api_component = "TestimonialsBlock"
    api_fields = {"items": {"type": "array", "items": TESTIMONIAL_SCHEMA}}

    variant = blocks.ChoiceBlock(
        choices=[("carousel", "Carousel"), ("masonry", "Masonry wall"), ("single", "Single quote")],
        default="carousel",
    )
    heading = blocks.CharBlock(required=False, default="", max_length=120)
    source = blocks.ChoiceBlock(
        choices=[("latest", "Latest"), ("manual", "Manual")], default="latest"
    )
    count = blocks.IntegerBlock(min_value=1, max_value=12, default=6)
    items = blocks.ListBlock(
        SnippetChooserBlock("cms.Testimonial"), default=[], help_text="Manual selection"
    )

    card_style = card_style_block()

    class Meta:
        icon = "openquote"
        label = "Testimonials"

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any]:
        from ..models import Testimonial

        data = super().get_api_representation(value, context)
        language = translation.get_language() or DEFAULT_LANGUAGE
        count = value.get("count") or 6
        if value.get("source") == "manual":
            chosen = [item.localized for item in value.get("items") or [] if item is not None]
        else:
            queryset = Testimonial.objects.filter(locale__language_code=language)
            if not queryset.exists():
                queryset = Testimonial.objects.filter(locale__language_code=DEFAULT_LANGUAGE)
            chosen = list(queryset.select_related("photo")[:count])
        data["items"] = [testimonial_payload(item) for item in chosen[:count]]
        return data
