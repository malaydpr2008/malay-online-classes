"""Block library: each block's API value has the documented shape (contracts/blocks.md)."""

from typing import Any

import pytest
from django.core.management import call_command
from django.test import Client

from cms.blocks import PageBodyBlock
from cms.schema import page_body_components

pytestmark = pytest.mark.django_db


def seeded_body(locale: str = "en") -> list[dict[str, Any]]:
    call_command("seed_cms")
    response = Client().get("/api/v1/cms/pages/resolve/", {"path": "/", "locale": locale})
    return response.json()["body"]


def check_against_schema(value: dict[str, Any], component: str) -> None:
    """Every documented property is present (and nothing else) — the web relies on it."""
    schema = page_body_components()[component]
    assert set(value) == set(schema["properties"]), component


def test_seeded_home_blocks_match_their_schema():
    names = {
        "hero": "HeroBlock",
        "stats": "StatsBlock",
        "feature_grid": "FeatureGridBlock",
        "cta_banner": "CtaBannerBlock",
        "faq": "FaqBlock",
    }
    for block in seeded_body():
        check_against_schema(block["value"], names[block["type"]])
        assert set(block["value"]["options"]) == {
            "theme",
            "spacing",
            "width",
            "anchor_id",
            "visible_on",
        }
        assert block["id"]


def test_home_block_values():
    body = {block["type"]: block["value"] for block in seeded_body()}
    hero = body["hero"]
    assert hero["secondary_cta"]["style"] == "secondary"
    assert hero["secondary_cta"]["link"] == {
        "label": "Visit our institute",
        "href": "/institute",
        "external": False,
    }
    assert [s["value"] for s in body["stats"]["items"]] == [100, 2, 0, 24]
    assert body["feature_grid"]["items"][0]["icon"] == "heart-handshake"
    assert body["feature_grid"]["items"][0]["link"] is None
    assert body["cta_banner"]["buttons"][0]["link"]["href"] == "/institute"
    faq = body["faq"]
    assert faq["faq_schema"] is True and faq["items"][0]["answer"].startswith("<p>")


def test_rich_text_and_heading_shapes():
    block = PageBodyBlock()
    value = block.to_python(
        [
            {"type": "rich_text", "value": {"body": "<p>Hi <script>x</script></p>"}},
            {"type": "heading", "value": {"title": "Section", "level": "h3", "align": "center"}},
        ]
    )
    rich, heading = block.get_api_representation(value)
    assert rich["value"]["body"] == "<p>Hi </p>"
    check_against_schema(rich["value"], "RichTextBlock")
    assert heading["value"]["level"] == "h3" and heading["value"]["align"] == "center"
    assert heading["value"]["options"]["theme"] == "default"  # defaults fill missing options
    check_against_schema(heading["value"], "HeadingBlock")
