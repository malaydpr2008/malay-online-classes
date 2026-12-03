"""Slice 016 research R3: a link can open WhatsApp with the partner institute.

Contract: contracts/site-api.md § Link.
"""

from urllib.parse import quote

import pytest
from django.utils import translation
from wagtail.blocks import StructBlockValidationError
from wagtail.models import Locale

from cms.blocks.common import LinkBlock
from institute.models import PartnerInstitute

from .factories import build_site

pytestmark = pytest.mark.django_db

EN_MESSAGE = "Hello Shreeji Tutorials, I would like to know about your classes."
HI_MESSAGE = "नमस्ते श्रीजी ट्यूटोरियल्स"


def value(block: LinkBlock, **fields):
    return block.to_python(
        {"label": "", "page": None, "url": "", "whatsapp": False, "call": False, **fields}
    )


@pytest.fixture
def partner() -> PartnerInstitute:
    english = PartnerInstitute.objects.create(
        locale=Locale.objects.get(language_code="en"),
        name="Shreeji Tutorials",
        whatsapp="919468739118",
    )
    hindi = english.copy_for_translation(Locale.objects.get(language_code="hi"))
    hindi.name = "श्रीजी ट्यूटोरियल्स"
    hindi.whatsapp_message = HI_MESSAGE
    hindi.save()
    return english


def test_whatsapp_link_uses_the_record_in_the_request_language(partner):
    block = LinkBlock()
    link = value(block, label="WhatsApp us", whatsapp=True)
    with translation.override("en"):
        assert block.get_api_representation(link) == {
            "label": "WhatsApp us",
            "href": "https://wa.me/919468739118?text=" + quote(EN_MESSAGE, safe=""),
            "external": True,
        }
    with translation.override("hi"):
        hindi = block.get_api_representation(link)
        assert hindi is not None
        assert hindi["href"] == ("https://wa.me/919468739118?text=" + quote(HI_MESSAGE, safe=""))


def test_whatsapp_link_is_omitted_without_a_record():
    block = LinkBlock()
    with translation.override("en"):
        link = value(block, label="WhatsApp us", whatsapp=True)
        assert block.get_api_representation(link) is None


def test_whatsapp_link_is_omitted_without_a_number(partner):
    PartnerInstitute.objects.update(whatsapp="")
    block = LinkBlock()
    with translation.override("hi"):
        link = value(block, label="WhatsApp us", whatsapp=True)
        assert block.get_api_representation(link) is None


def test_whatsapp_is_a_target_of_its_own():
    block = LinkBlock(optional=False)
    assert block.clean(value(block, label="WhatsApp us", whatsapp=True))
    with pytest.raises(StructBlockValidationError) as caught:
        block.clean(value(block, label="Both", url="/courses", whatsapp=True))
    assert "exactly one" in str(caught.value.block_errors["url"])
    with pytest.raises(StructBlockValidationError):
        block.clean(value(block, label="None"))


def test_whatsapp_needs_a_label():
    block = LinkBlock()
    with pytest.raises(StructBlockValidationError):
        block.clean(value(block, whatsapp=True))


def test_page_and_url_links_are_unchanged():
    site = build_site()
    block = LinkBlock()
    assert block.get_api_representation(value(block, label="About", page=site["about"].pk)) == {
        "label": "About",
        "href": "/about",
        "external": False,
    }
    assert block.get_api_representation(value(block, label="Courses", url="/courses")) == {
        "label": "Courses",
        "href": "/courses",
        "external": False,
    }
    with pytest.raises(StructBlockValidationError):
        block.clean(value(block, label="Both", page=site["about"].pk, url="/courses"))


def test_call_link_dials_the_partner_phone(partner):
    """Slice 017 research R2: "Call" is a target of its own, from the same record."""
    PartnerInstitute.objects.update(phone="+91 94687 39118")
    block = LinkBlock()
    link = value(block, label="Call", call=True)
    for language in ("en", "hi"):
        with translation.override(language):
            assert block.get_api_representation(link) == {
                "label": "Call",
                "href": "tel:+919468739118",
                "external": False,
            }


def test_call_link_is_omitted_without_a_phone(partner):
    block = LinkBlock()
    with translation.override("en"):
        assert block.get_api_representation(value(block, label="Call", call=True)) is None


def test_call_is_exclusive_with_the_other_targets():
    block = LinkBlock(optional=False)
    assert block.clean(value(block, label="Call", call=True))
    for other in ({"whatsapp": True}, {"url": "/courses"}):
        with pytest.raises(StructBlockValidationError) as caught:
            block.clean(value(block, label="Both", call=True, **other))
        assert "WhatsApp or Call (exactly one)" in str(caught.value.block_errors["url"])
