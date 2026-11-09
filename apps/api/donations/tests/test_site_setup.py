"""Slice 009 research R1: the Donate page: one per language, slug `donate`, sitemap and card."""

import pytest
from django.core.exceptions import ValidationError
from django.test import Client

from cms.models import StandardPage, reserved_slug_error
from cms.tests.factories import build_site, hero
from donations.models import DonatePage
from donations.site_setup import ensure_donate_page
from sharing import cards, sitemap

pytestmark = pytest.mark.django_db


@pytest.fixture
def pages():
    return build_site()


def resolve(path: str, locale: str = "en"):
    return Client().get("/api/v1/cms/pages/resolve/", {"path": path, "locale": locale})


def test_ensure_is_idempotent_and_translates(pages):
    page = ensure_donate_page({"en": [hero("Help us")], "hi": [hero("हमारी मदद करें")]})
    again = ensure_donate_page({"en": [hero("Something else")]})
    assert again.pk == page.pk
    assert DonatePage.objects.count() == 2  # en + hi
    hindi = DonatePage.objects.get(locale__language_code="hi")
    assert hindi.title == "हमारे लक्ष्य और सहयोग" and hindi.live
    assert page.body[0].value["title"] == "Help us"  # existing content is kept


def test_only_the_donate_page_may_use_the_reserved_slug(pages):
    home = pages["home"]
    assert reserved_slug_error("donate", home) is not None
    assert reserved_slug_error("donate", home, StandardPage()) is not None
    assert reserved_slug_error("donate", home, DonatePage()) is None
    assert reserved_slug_error("answers", home, DonatePage()) is not None


def test_slug_must_be_donate_and_only_one_per_home(pages):
    home = pages["home"]
    wrong = DonatePage(title="Give", slug="give")
    with pytest.raises(ValidationError):
        home.add_child(instance=wrong)
    ensure_donate_page()
    assert not DonatePage.can_create_at(home)


def test_page_resolves_with_its_own_type_but_is_not_a_catch_all_path(pages):
    ensure_donate_page({"en": [hero("Help us")]})
    response = resolve("/donate", "hi")
    assert response.status_code == 200
    data = response.json()
    assert data["page_type"] == "donate"
    assert data["title"] == "हमारे लक्ष्य और सहयोग"
    paths = Client().get("/api/v1/cms/pages/paths/").json()
    assert "/donate" not in [entry["path"] for entry in paths]  # its own web route renders it


def test_donate_is_in_the_sitemap_and_has_a_preview_card(pages):
    page = ensure_donate_page()
    entries = {entry["path"]: entry for entry in sitemap.pages_section()}
    assert set(entries["/donate"]["locales"]) == {"en", "hi"}
    card = cards.resolve_card(cards.PAGE, str(page.translation_key), "hi")
    assert card is not None and card.title == "हमारे लक्ष्य और सहयोग"
