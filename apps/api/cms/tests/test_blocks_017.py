"""Slice 017 blocks: #28 Contact & map, #36 Institute gallery (contracts/blocks.md)."""

import datetime

import pytest
from django.utils import translation
from wagtail.models import Locale

from cms.blocks import LessonBodyBlock, PageBodyBlock
from cms.blocks.contact_map import ContactMapBlock
from institute.models import PartnerInstitute

from .factories import OPTIONS
from .test_blocks import check_against_schema

pytestmark = pytest.mark.django_db


def api(block, raw):
    return block.get_api_representation(block.to_python(raw))


def contact(**extra):
    return {"heading": "", "show_hours": True, "show_directions": True, "options": OPTIONS, **extra}


@pytest.fixture
def partner() -> PartnerInstitute:
    english = PartnerInstitute.objects.create(
        locale=Locale.objects.get(language_code="en"),
        name="Shreeji Tutorials",
        address="BM70, Brahmsthali, New Colony, Dungarpur, Rajasthan",
        whatsapp="919468739118",
        phone="+91 94687 39118",
        opens_at=datetime.time(10),
        closes_at=datetime.time(20),
    )
    hindi = english.copy_for_translation(Locale.objects.get(language_code="hi"))
    hindi.name = "श्रीजी ट्यूटोरियल्स"
    hindi.address = "बीएम70, ब्रह्मस्थली, न्यू कॉलोनी, डूंगरपुर, राजस्थान"
    hindi.save()
    return english


@pytest.mark.parametrize("name", ["contact_map", "institute_gallery"])
def test_page_blocks_not_lesson_blocks(name):
    assert name in PageBodyBlock.base_blocks
    assert name not in LessonBodyBlock.base_blocks


def test_contact_block_carries_the_record_in_the_request_language(partner):
    block = ContactMapBlock()
    with translation.override("hi"):
        data = api(block, contact())
    check_against_schema(data, "ContactMapBlock")
    institute = data["institute"]
    assert institute["name"] == "श्रीजी ट्यूटोरियल्स"
    assert institute["tel_href"] == "tel:+919468739118"
    assert institute["whatsapp_href"].startswith("https://wa.me/919468739118?text=")
    assert institute["directions_href"].startswith("https://www.google.com/maps/search/")
    assert institute["hours"] == {"opens": "10:00", "closes": "20:00", "days": []}


def test_contact_block_is_empty_without_a_record():
    with translation.override("en"):
        data = api(ContactMapBlock(), contact(heading="Visit us"))
    assert data["institute"] is None
    assert data["heading"] == "Visit us"
