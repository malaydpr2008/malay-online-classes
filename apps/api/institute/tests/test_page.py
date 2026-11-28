"""Slice 016 research R1: the institute page owns the reserved slug `institute`, once per home."""

from unittest import mock

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import Client

from cms.models import NavigationMenu, StandardPage, reserved_slug_error
from cms.tests.factories import build_site
from institute.models import InstitutePage

pytestmark = pytest.mark.django_db


@pytest.fixture
def pages():
    return build_site()


def test_only_the_institute_page_may_use_the_reserved_slug(pages):
    home = pages["home"]
    assert reserved_slug_error("institute", home) is not None
    assert reserved_slug_error("institute", home, StandardPage()) is not None
    assert reserved_slug_error("institute", home, InstitutePage()) is None
    assert reserved_slug_error("donate", home, InstitutePage()) is not None


def test_slug_must_be_institute(pages):
    with pytest.raises(ValidationError) as caught:
        pages["home"].add_child(instance=InstitutePage(title="Shreeji", slug="shreeji"))
    assert caught.value.message_dict["slug"] == ["The institute page's slug must be “institute”."]


def test_one_institute_page_per_home(pages):
    home = pages["home"]
    assert InstitutePage.can_create_at(home)
    home.add_child(instance=InstitutePage(title="Shreeji Tutorials", slug="institute"))
    assert not InstitutePage.can_create_at(home)


def test_only_under_a_home_page(pages):
    assert not InstitutePage.can_create_at(pages["about"])


# ── 016 US3: every link to /institute appears only while the page is live (research R1) ────────


def _site(locale: str = "en") -> dict:
    return Client().get("/api/v1/cms/site/", {"locale": locale}).json()


def _home(locale: str = "en") -> list[dict]:
    return (
        Client().get("/api/v1/cms/pages/resolve/", {"path": "/", "locale": locale}).json()["body"]
    )


def _links_to_institute(locale: str) -> dict[str, bool]:
    body = _home(locale)
    hero = body[0]["value"]["secondary_cta"]
    band = body[7]["value"]["buttons"]
    navigation = _site(locale)["navigation"]
    footer = [link for column in _site(locale)["footer"]["columns"] for link in column["links"]]
    return {
        "menu": any(link["href"] == "/institute" for link in navigation),
        "footer": any(link["href"] == "/institute" for link in footer),
        "hero": bool(hero) and hero["link"]["href"] == "/institute",
        "band": any(button["link"]["href"] == "/institute" for button in band),
    }


def _resolves(locale: str = "en") -> int:
    response = Client().get("/api/v1/cms/pages/resolve/", {"path": "/institute", "locale": locale})
    return response.status_code


def _in_paths() -> bool:
    paths = Client().get("/api/v1/cms/pages/paths/").json()
    return any(item["path"] == "/institute" for item in paths)


def test_links_follow_publishing():
    call_command("seed_cms")
    page = InstitutePage.objects.get()
    for locale in ("en", "hi"):
        assert _links_to_institute(locale) == dict.fromkeys(
            ("menu", "footer", "hero", "band"), False
        )
    assert _resolves() == 404 and not _in_paths()

    with mock.patch("cms.revalidate.schedule") as schedule:
        page.save_revision().publish()
    assert schedule.called
    for locale in ("en", "hi"):
        assert _links_to_institute(locale) == dict.fromkeys(
            ("menu", "footer", "hero", "band"), True
        )
    assert _resolves() == 200 and _resolves("hi") == 200  # Hindi falls back to English
    assert _in_paths()
    labels = [link["label"] for link in _site("hi")["navigation"]]
    assert "श्रीजी ट्यूटोरियल्स" in labels

    page.refresh_from_db()
    page.unpublish()
    for locale in ("en", "hi"):
        assert _links_to_institute(locale) == dict.fromkeys(
            ("menu", "footer", "hero", "band"), False
        )
    assert _resolves() == 404 and not _in_paths()


def test_menu_order_puts_shreeji_tutorials_between_answers_and_donate():
    call_command("seed_cms")
    InstitutePage.objects.get().save_revision().publish()
    assert [link["href"] for link in _site()["navigation"]] == [
        "/courses",
        "/answers",
        "/institute",
        "/donate",
    ]


def test_older_menus_and_footers_are_upgraded_to_the_page_link():
    """Sites seeded before slice 016 link the URL /institute (a 404 while the page is a draft)."""
    call_command("seed_cms")
    page = InstitutePage.objects.get()
    for menu in NavigationMenu.objects.all():
        raw = [dict(item) for item in menu.items.raw_data]
        for item in raw:
            if item["value"].get("page") == page.pk:
                item["value"] = {"label": "Institute", "page": None, "url": "/institute"}
        menu.items = raw
        menu.save()
    custom = NavigationMenu.objects.get(locale__language_code="en")
    raw = [*custom.items.raw_data, {"type": "link", "value": {"label": "Blog", "url": "/blog"}}]
    custom.items = raw
    custom.save()

    call_command("seed_cms")
    call_command("seed_cms")  # idempotent
    page.save_revision().publish()
    english = _site()["navigation"]
    assert {"label": "Shreeji Tutorials", "href": "/institute", "external": False} in english
    assert english[-1]["href"] == "/blog"  # other links an Editor made stay
    assert "श्रीजी ट्यूटोरियल्स" in [link["label"] for link in _site("hi")["navigation"]]


def test_live_institute_page_is_in_the_sitemap_and_has_a_card():
    from sharing import cards, sitemap

    call_command("seed_cms")
    page = InstitutePage.objects.get()
    assert "/institute" not in [entry["path"] for entry in sitemap.pages_section()]
    assert cards.resolve_card("page", str(page.translation_key), "en") is None
    page.save_revision().publish()
    assert "/institute" in [entry["path"] for entry in sitemap.pages_section()]
    assert cards.resolve_card("page", str(page.translation_key), "en") is not None
