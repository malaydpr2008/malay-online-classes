from __future__ import annotations

from typing import Any

from wagtail import blocks

from .common import LibraryBlock, nullable, ref


class ContactMapBlock(LibraryBlock):
    """#28 Contact & map: the partner institute's address, hours, WhatsApp, call and directions.

    Everything comes from Settings → Partner institute in the request language (slice 017 FR-014).
    "Get directions" is a link to Google Maps: no map is embedded and no map service is contacted
    (research R3).
    """

    api_component = "ContactMapBlock"
    api_fields = {"institute": nullable(ref("PartnerInstitute"))}

    heading = blocks.CharBlock(
        required=False, default="", max_length=120, help_text="Empty: “Visit us”"
    )
    show_hours = blocks.BooleanBlock(required=False, default=True)
    show_directions = blocks.BooleanBlock(required=False, default=True, label="Show directions")

    class Meta:
        icon = "site"
        label = "Contact & map"

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any]:
        from django.utils.translation import get_language

        from institute.api import institute_payload

        from ..paths import DEFAULT_LANGUAGE

        data = super().get_api_representation(value, context)
        data["institute"] = institute_payload(get_language() or DEFAULT_LANGUAGE)
        return data
