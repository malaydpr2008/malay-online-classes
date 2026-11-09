"""Slice 009 blocks: #24 UPI donation card (contracts/blocks.md)."""

import pytest
from wagtail.blocks import StructBlockValidationError

from cms.blocks import LessonBodyBlock, PageBodyBlock
from cms.blocks.upi_donation import UpiDonationBlock
from cms.models import SiteSettings

from .factories import OPTIONS
from .test_blocks import check_against_schema

pytestmark = pytest.mark.django_db


def api(block, raw):
    return block.get_api_representation(block.to_python(raw))


def card(**extra):
    return {"variant": "full", "heading": "Support free learning", "appeal": "Every rupee helps.",
            "amounts": [100, 500], "options": OPTIONS, **extra}  # fmt: skip


def set_upi(vpa="malay@okaxis", prefill=False):
    settings = SiteSettings.load()
    settings.upi_vpa = vpa
    settings.upi_prefill_amounts = prefill
    settings.save()


def test_card_is_a_page_block_not_a_lesson_block():
    assert "upi_donation" in PageBodyBlock.base_blocks
    assert "upi_donation" not in LessonBodyBlock.base_blocks


def test_without_a_upi_id_the_payload_is_null_and_amounts_are_hints():
    data = api(UpiDonationBlock(), card())
    check_against_schema(data, "UpiDonationBlock")
    assert data["upi"] is None
    assert data["amounts"] == [{"rupees": 100, "link": None}, {"rupees": 500, "link": None}]
    assert data["donate_href"] == "/donate" and data["tell_us_href"] == "/donate/tell-us"


def test_with_a_upi_id_the_card_carries_the_site_payload():
    set_upi()
    data = api(UpiDonationBlock(), card())
    check_against_schema(data, "UpiDonationBlock")
    assert data["upi"]["vpa"] == "malay@okaxis"
    assert data["upi"]["link"].startswith("upi://pay?pa=malay@okaxis&")
    assert all(option["link"] is None for option in data["amounts"])


def test_prefill_on_turns_amounts_into_links():
    set_upi(prefill=True)
    data = api(UpiDonationBlock(), card(amounts=[500]))
    assert data["amounts"][0]["link"] == data["upi"]["link"] + "&am=500.00"
    assert "am=" not in data["upi"]["qr_text"]


def test_amount_limits():
    block = UpiDonationBlock()
    with pytest.raises(StructBlockValidationError):
        block.clean(block.to_python(card(amounts=[0])))
    with pytest.raises(StructBlockValidationError):
        block.clean(block.to_python(card(amounts=[1, 2, 3, 4, 5, 6, 7])))
    block.clean(block.to_python(card(variant="compact", amounts=[])))
