"""Slice 016 contracts/site-api.md: the partner institute payload and its WhatsApp link."""

import datetime
from typing import Any
from urllib.parse import quote, unquote

import pytest
from wagtail.models import Locale

from institute.api import institute_payload, partner, whatsapp_href
from institute.models import PartnerInstitute

pytestmark = pytest.mark.django_db

HINDI_MESSAGE = "नमस्ते श्रीजी ट्यूटोरियल्स, मुझे आपकी कक्षाओं के बारे में जानना है।"


def payload(language: str) -> dict[str, Any]:
    data = institute_payload(language)
    assert data is not None
    return data


def locale(language: str) -> Locale:
    return Locale.objects.get(language_code=language)


@pytest.fixture
def english() -> PartnerInstitute:
    return PartnerInstitute.objects.create(
        locale=locale("en"),
        name="Shreeji Tutorials",
        address="BM70, Brahmsthali, New Colony, Dungarpur, Rajasthan",
        whatsapp="919468739118",
        phone="+91 94687 39118",
        opens_at=datetime.time(10),
        closes_at=datetime.time(20),
        open_days=[6, 1, 3, 2, 5, 4],
    )


@pytest.fixture
def hindi(english: PartnerInstitute) -> PartnerInstitute:
    record = english.copy_for_translation(locale("hi"))
    record.name = "श्रीजी ट्यूटोरियल्स"
    record.address = "बीएम70, ब्रह्मस्थली, न्यू कॉलोनी, डूंगरपुर, राजस्थान"
    record.whatsapp_message = HINDI_MESSAGE
    record.save()
    return record


def test_nothing_without_a_record():
    assert partner("en") is None
    assert institute_payload("en") is None
    assert institute_payload("hi") is None
    assert whatsapp_href(None) is None


def test_english_shape(english):
    assert institute_payload("en") == {
        "name": "Shreeji Tutorials",
        "address": "BM70, Brahmsthali, New Colony, Dungarpur, Rajasthan",
        "phone": "+91 94687 39118",
        "whatsapp_href": "https://wa.me/919468739118?text="
        + quote(english.whatsapp_message, safe=""),
        "tel_href": "tel:+919468739118",
        "directions_href": "https://www.google.com/maps/search/?api=1&query="
        + quote(english.address, safe=""),
        "hours": {"opens": "10:00", "closes": "20:00", "days": [1, 2, 3, 4, 5, 6]},
    }


def test_hindi_falls_back_to_english_without_a_translation(english):
    assert payload("hi")["name"] == "Shreeji Tutorials"


def test_hindi_shape_uses_translated_text_and_shared_contact(hindi):
    data = payload("hi")
    assert data["name"] == "श्रीजी ट्यूटोरियल्स"
    assert data["address"].startswith("बीएम70")
    assert data["phone"] == "+91 94687 39118"
    assert data["hours"] == {"opens": "10:00", "closes": "20:00", "days": [1, 2, 3, 4, 5, 6]}
    href = data["whatsapp_href"]
    assert href.startswith("https://wa.me/919468739118?text=")
    assert payload("en")["whatsapp_href"] != href  # each language has its own message


def test_hindi_message_is_percent_encoded_as_utf8(hindi):
    href = whatsapp_href(hindi)
    assert href is not None
    text = href.split("?text=", 1)[1]
    assert text.isascii() and " " not in text and "," not in text
    assert text.startswith("%E0%A4%A8")  # "न" in UTF-8
    assert unquote(text) == HINDI_MESSAGE


def test_no_link_without_a_number(english):
    english.whatsapp = ""
    english.save()
    assert payload("en")["whatsapp_href"] is None


@pytest.mark.parametrize("missing", ["opens_at", "closes_at"])
def test_hours_need_both_times(english, missing):
    setattr(english, missing, None)
    english.save()
    assert payload("en")["hours"] is None


def test_hours_without_days_and_with_minutes(english):
    english.open_days = []
    english.opens_at = datetime.time(10, 30)
    english.save()
    assert payload("en")["hours"] == {"opens": "10:30", "closes": "20:00", "days": []}
