"""The partner institute's public data (contracts/site-api.md, research R3).

The WhatsApp, call and directions links are built here, never by the web or an Editor (016 FR-007,
017 FR-012): blocks and the footer render the `href` they are given.
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import quote

from cms.paths import DEFAULT_LANGUAGE

from .models import PartnerInstitute


def partner(language: str) -> PartnerInstitute | None:
    """The record in `language`, falling back to English (like the other site chrome)."""
    records = PartnerInstitute.objects.select_related("locale")
    found = records.filter(locale__language_code=language).first()
    if found is None and language != DEFAULT_LANGUAGE:
        found = records.filter(locale__language_code=DEFAULT_LANGUAGE).first()
    return found


def whatsapp_href(record: PartnerInstitute | None) -> str | None:
    """`https://wa.me/<digits>?text=<message>`, or None without a number."""
    if record is None or not record.whatsapp:
        return None
    return f"https://wa.me/{record.whatsapp}?text={quote(record.whatsapp_message, safe='')}"


def tel_href(record: PartnerInstitute | None) -> str | None:
    """`tel:+<digits>` (017 research R2), or None without a phone number."""
    if record is None:
        return None
    digits = re.sub(r"\D", "", record.phone or "")
    return f"tel:+{digits}" if digits else None


def directions_href(record: PartnerInstitute | None) -> str | None:
    """The map link when set, else a Google Maps search for the address (017 research R3)."""
    if record is None:
        return None
    if record.map_link:
        return record.map_link
    address = " ".join((record.address or "").split())
    if not address:
        return None
    return f"https://www.google.com/maps/search/?api=1&query={quote(address, safe='')}"


def hours_payload(record: PartnerInstitute) -> dict[str, Any] | None:
    if record.opens_at is None or record.closes_at is None:
        return None
    return {
        "opens": record.opens_at.strftime("%H:%M"),
        "closes": record.closes_at.strftime("%H:%M"),
        "days": sorted(set(record.open_days or [])),
    }


def institute_payload(language: str) -> dict[str, Any] | None:
    record = partner(language)
    if record is None:
        return None
    return {
        "name": record.name,
        "address": record.address,
        "phone": record.phone,
        "whatsapp_href": whatsapp_href(record),
        "tel_href": tel_href(record),
        "directions_href": directions_href(record),
        "hours": hours_payload(record),
    }
