"""Slice 018a US2: button style, size, icon; older buttons keep their look (FR-017, FR-018)."""

from typing import Any

import pytest
from wagtail.models import Page

from cms.blocks import PageBodyBlock
from cms.blocks.common import BUTTON_ICONS, CtaBlock
from cms.blocks.image_text import ImageTextBlock
from cms.models import StandardPage
from cms.schema import page_body_components

from .factories import build_site, cta, hero

pytestmark = pytest.mark.django_db


def rep(block: CtaBlock, raw: dict[str, Any]) -> dict[str, Any] | None:
    return block.get_api_representation(block.to_python(raw))


def test_choices_and_defaults():
    block = CtaBlock()
    assert [c[0] for c in block.child_blocks["style"].field.choices] == [
        "solid",
        "outline",
        "ghost",
        "link",
    ]
    assert block.child_blocks["style"].get_default() == "solid"
    assert block.child_blocks["size"].get_default() == "lg"
    assert block.child_blocks["icon"].get_default() == ""
    assert [name for name, _label in BUTTON_ICONS] == [
        "arrow-right", "external-link", "download", "play", "whatsapp", "phone", "mail",
        "map-pin", "calendar", "heart", "book-open",
    ]  # fmt: skip


def test_legacy_primary_and_secondary_keep_their_look():
    block = CtaBlock()
    assert rep(block, cta("Go", "/courses", "primary")) == {
        "link": {"label": "Go", "href": "/courses", "external": False},
        "style": "solid",
        "size": "lg",
        "icon": "arrow-right",
    }
    secondary = rep(block, cta("Go", "/courses", "secondary"))
    assert secondary is not None
    assert (secondary["style"], secondary["size"], secondary["icon"]) == ("outline", "lg", None)


def test_image_text_buttons_were_medium_and_stay_medium():
    block = ImageTextBlock().child_blocks["cta"]
    legacy = rep(block, cta("Go", "/courses", "primary"))
    assert legacy is not None and legacy["size"] == "md"
    assert block.child_blocks["size"].get_default() == "md"


def test_new_values_round_trip():
    block = CtaBlock()
    raw = {**cta("Call", "tel:+910000000000"), "style": "ghost", "size": "sm", "icon": "phone"}
    value = block.to_python(raw)
    assert block.get_prep_value(value)["style"] == "ghost"
    result = rep(block, raw)
    assert result is not None
    assert (result["style"], result["size"], result["icon"]) == ("ghost", "sm", "phone")


def test_legacy_values_in_pages_and_revisions_read_as_new():
    build_site()
    home = Page.objects.get(depth=2, locale__language_code="en").specific
    home.body = PageBodyBlock().to_python([hero(primary_cta=cta("Browse", "/courses", "primary"))])
    revision = home.save_revision()
    for page in (home, revision.as_object()):
        value = page.body.stream_block.get_api_representation(page.body)[0]["value"]
        assert value["primary_cta"]["style"] == "solid"
        assert value["primary_cta"]["icon"] == "arrow-right"


def test_saving_writes_the_new_vocabulary():
    build_site()
    about = StandardPage.objects.get(slug="about", locale__language_code="en")
    about.body = PageBodyBlock().to_python(
        [hero(primary_cta=cta("Browse", "/courses", "secondary"))]
    )
    assert about.body[0].value  # the editor form reads every block before it saves
    about.save()
    about.refresh_from_db()
    stored = about.body.raw_data[0]["value"]["primary_cta"]
    assert (stored["style"], stored["size"], stored["icon"]) == ("outline", "lg", "")


def test_schema():
    schema = page_body_components()["Cta"]
    assert schema["properties"]["style"]["enum"] == ["solid", "outline", "ghost", "link"]
    assert schema["properties"]["size"]["enum"] == ["sm", "md", "lg"]
    assert {"type": "null"} in schema["properties"]["icon"]["oneOf"]
    assert schema["required"] == ["link", "style", "size", "icon"]
