"""#24 UPI donation card (slice 009, research R2 to R7, contracts/blocks.md).

The UPI link, the iOS app links and the amount links come from `donations.upi` (Site settings), so
the web block only renders them. No UPI ID: `upi` is null (the full card then renders nothing).
"""

from __future__ import annotations

from typing import Any

from wagtail import blocks

from .common import LibraryBlock, nullable, ref


class UpiDonationBlock(LibraryBlock):
    api_component = "UpiDonationBlock"
    api_fields = {
        "upi": nullable(ref("UpiPayload")),
        "amounts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "rupees": {"type": "integer"},
                    "link": {"type": ["string", "null"]},
                },
                "required": ["rupees", "link"],
            },
            "description": "Suggested amounts; `link` only when the Admin allows prefilled amounts",
        },
        "donate_href": {"type": "string"},
        "tell_us_href": {"type": "string"},
    }

    variant = blocks.ChoiceBlock(
        choices=[("full", "Full (QR, amounts, UPI ID)"), ("compact", "Compact (link to Donate)")],
        default="full",
    )
    heading = blocks.CharBlock(required=False, default="", max_length=120)
    appeal = blocks.TextBlock(required=False, default="", max_length=300)
    amounts = blocks.ListBlock(
        blocks.IntegerBlock(min_value=1, max_value=100000),
        default=[],
        max_num=6,
        help_text="Suggested amounts in whole rupees (up to 6). Not shown on the compact card.",
    )

    class Meta:
        icon = "pick"
        label = "UPI donation card"

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any]:
        from donations.upi import amount_options, site_payload

        data = super().get_api_representation(value, context)
        payload = site_payload()
        data["upi"] = payload
        data["amounts"] = amount_options(payload, list(value.get("amounts") or []))
        data["donate_href"] = "/donate"
        data["tell_us_href"] = "/donate/tell-us"
        return data
