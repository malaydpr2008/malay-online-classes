"""Start from on a new standard page (slice 018c US1, FR-001, FR-002)."""

from __future__ import annotations

from typing import Any

import pytest
from wagtail.test.utils.form_data import nested_form_data, streamfield

from accounts import roles
from cms import starters
from cms.models import StandardPage

from .factories import OPTIONS, build_site, staff_client

pytestmark = pytest.mark.django_db


@pytest.fixture
def site() -> dict[str, Any]:
    return build_site()


@pytest.fixture
def editor() -> Any:
    return staff_client("pages-editor@example.com", roles.CONTENT_EDITOR)


def add(client: Any, parent: Any, slug: str, start_from: str = "", body: Any = None) -> Any:
    data = nested_form_data(
        {
            "title": slug.replace("-", " ").title(),
            "slug": slug,
            "start_from": start_from,
            "body": streamfield(body or []),
        }
    )
    return client.post(f"/cms-admin/pages/add/cms/standardpage/{parent.pk}/", data)


def _types(page: StandardPage) -> list[str]:
    return [block.block_type for block in page.get_latest_revision_as_object().body]


def test_about_fills_the_body_in_english(site: dict[str, Any], editor: Any) -> None:
    response = add(editor, site["home"], "about-us", start_from="about")
    assert response.status_code == 302, response.content.decode()[:800]
    page = StandardPage.objects.get(slug="about-us")
    assert _types(page) == [block["type"] for block in starters.body("about", "en")]
    hero = page.get_latest_revision_as_object().body[0].value
    assert hero["title"] == starters.TEXTS["en"]["about_title"]


def test_under_the_hindi_home_the_text_is_hindi(site: dict[str, Any], editor: Any) -> None:
    response = add(editor, site["hi_home"], "hamare-bare-mein", start_from="about")
    assert response.status_code == 302, response.content.decode()[:800]
    page = StandardPage.objects.get(slug="hamare-bare-mein")
    hero = page.get_latest_revision_as_object().body[0].value
    assert hero["title"] == starters.TEXTS["hi"]["about_title"]


def test_no_choice_starts_empty(site: dict[str, Any], editor: Any) -> None:
    add(editor, site["home"], "blank-page")
    assert _types(StandardPage.objects.get(slug="blank-page")) == []


def test_blocks_already_added_are_kept(site: dict[str, Any], editor: Any) -> None:
    mine = ("divider", {"style": "dots", "options": OPTIONS})
    response = add(editor, site["home"], "own-blocks", start_from="contact", body=[mine])
    assert response.status_code == 302, response.content.decode()[:800]
    assert _types(StandardPage.objects.get(slug="own-blocks")) == ["divider"]


def test_editing_offers_no_template(site: dict[str, Any], editor: Any) -> None:
    html = editor.get(f"/cms-admin/pages/{site['about'].pk}/edit/").content.decode()
    assert 'name="start_from"' not in html
    add_html = editor.get(f"/cms-admin/pages/add/cms/standardpage/{site['home'].pk}/")
    assert 'name="start_from"' in add_html.content.decode()


def test_legal_pages_offer_no_template(site: dict[str, Any], editor: Any) -> None:
    legal = StandardPage.objects.get(slug="legal", locale__language_code="en")
    html = editor.get(f"/cms-admin/pages/add/cms/legalpage/{legal.pk}/").content.decode()
    assert 'name="start_from"' not in html
