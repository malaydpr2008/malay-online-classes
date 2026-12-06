"""`seed_cms --layout-sample` (018a T038, US4): a landing page built only from library blocks."""

from __future__ import annotations

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from wagtail.models import Page

from cms.layout_sample import PROMO, SECTIONS
from cms.models import SavedBlock

pytestmark = pytest.mark.django_db
RESOLVE = "/api/v1/cms/pages/resolve/"


@pytest.fixture
def sampled():
    call_command("seed_cms", layout_sample=True, verbosity=0)


def body(client, path: str, locale: str = "en") -> list[dict]:
    response = client.get(RESOLVE, {"path": path, "locale": locale})
    assert response.status_code == 200, response.content
    return response.json()["body"]


def test_the_sample_uses_every_layout_tool(sampled, client):
    blocks = body(client, "/landing-sample")
    sections = [b["value"] for b in blocks if b["type"] == "section"]
    assert {s["layout"] for s in sections} == {layout for layout, _, _ in SECTIONS}
    assert {s["options"]["theme"] for s in sections} >= {
        "default", "muted", "brand", "accent", "dark", "gradient"
    }  # fmt: skip
    assert any(s["background"] for s in sections)
    buttons = [
        button
        for s in sections
        for column in s["columns"]
        for child in column["blocks"]
        if child["type"] == "button_row"
        for button in child["value"]["buttons"]
    ]
    assert {(b["style"], b["size"]) for b in buttons} >= {
        (style, size)
        for style in ("solid", "outline", "ghost", "link")
        for size in ("sm", "md", "lg")
    }
    assert any(b["icon"] for b in buttons)
    styles = {b["value"].get("card_style") for b in blocks if "card_style" in b["value"]}
    assert {"outlined", "elevated"} <= styles
    assert blocks[-2]["type"] == "cta_banner"  # the saved block, resolved
    assert "saved_block" not in str(blocks)


def test_the_saved_promo_is_shared_and_bilingual(sampled, client):
    more = body(client, "/landing-sample/more")
    column = more[0]["value"]["columns"][1]["blocks"]
    assert column[0]["type"] == "cta_banner"
    assert column[0]["value"]["title"] == "Start learning today"
    hindi = body(client, "/landing-sample", "hi")
    assert hindi[-2]["value"]["title"] == "आज ही सीखना शुरू करें"


def test_running_twice_changes_nothing_else(sampled):
    pages, promos = Page.objects.count(), SavedBlock.objects.filter(name=PROMO).count()
    call_command("seed_cms", layout_sample=True, verbosity=0)
    assert Page.objects.count() == pages
    assert SavedBlock.objects.filter(name=PROMO).count() == promos == 2  # en + hi


def test_production_refuses_the_sample(settings):
    settings.MOC_ENFORCE_PROD_CHECKS = True
    with pytest.raises(CommandError, match="never runs in production"):
        call_command("seed_cms", layout_sample=True, verbosity=0)


def test_layout_timing_compares_saved_and_inlined(sampled):
    from io import StringIO

    out = StringIO()
    call_command("layout_timing", runs=2, stdout=out)
    lines = out.getvalue().splitlines()
    assert lines[0].startswith("/landing-sample (en), 2 runs, 1 saved block(s)")
    assert [line.split()[0] for line in lines[2:]] == ["saved", "inlined"]
