"""#35 Supporters wall (slice 009, research R10): donors an Admin approved, resolved by the API."""

from __future__ import annotations

from typing import Any

from wagtail import blocks

from .common import LibraryBlock, card_style_block

ENTRY_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "message": {"type": "string"},
        "month": {"type": "string", "description": "YYYY-MM (when it was approved, IST)"},
    },
    "required": ["name", "message", "month"],
}


class SupportersWallBlock(LibraryBlock):
    api_component = "SupportersWallBlock"
    api_fields = {"entries": {"type": "array", "items": ENTRY_SCHEMA}}

    heading = blocks.CharBlock(required=False, default="", max_length=120)
    limit = blocks.IntegerBlock(min_value=6, max_value=60, default=24)

    card_style = card_style_block()

    class Meta:
        icon = "group"
        label = "Supporters wall"

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any]:
        from donations.selectors import wall

        data = super().get_api_representation(value, context)
        data["entries"] = wall(value.get("limit") or 24)
        return data
