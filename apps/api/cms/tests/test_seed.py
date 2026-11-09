"""FR-026: the seed creates the default content once, in both languages."""

import pytest
from django.core.management import call_command
from django.test import Client

from cms.models import Footer, HomePage, LegalPage, NavigationMenu

pytestmark = pytest.mark.django_db


def resolve(path, locale="en"):
    return Client().get("/api/v1/cms/pages/resolve/", {"path": path, "locale": locale}).json()


def test_seed_creates_home_legal_and_chrome_and_is_idempotent():
    call_command("seed_cms")
    call_command("seed_cms")
    assert HomePage.objects.count() == 2
    assert LegalPage.objects.count() == 4
    assert NavigationMenu.objects.count() == 2 and Footer.objects.count() == 2
    nav = NavigationMenu.objects.order_by("locale__language_code")
    assert nav[0].translation_key == nav[1].translation_key  # linked translations

    en = resolve("/")
    assert [b["type"] for b in en["body"]] == [
        "hero",
        "stats",
        "continue_learning",
        "feature_grid",
        "qa_highlights",
        "cta_banner",
        "upi_donation",
        "faq",
    ]
    assert en["body"][-2]["value"]["variant"] == "compact"
    assert en["seo"]["title"].startswith("Free video and text courses")
    hi = resolve("/", "hi")
    assert hi["fallback"] is False
    assert hi["body"][0]["value"]["title"].startswith("अपनी भाषा")
    privacy = resolve("/legal/privacy", "hi")
    assert privacy["page_type"] == "legal" and privacy["legal"]["version"] == "0.1"


def test_force_resets_an_edited_home():
    call_command("seed_cms")
    home = HomePage.objects.get(locale__language_code="en")
    home.body = []
    home.save_revision().publish()
    call_command("seed_cms")
    assert resolve("/")["body"] == []
    call_command("seed_cms", "--force")
    assert resolve("/")["body"][0]["type"] == "hero"


def test_seed_creates_the_donate_page_in_both_languages():
    from cms.tests.test_blocks import check_against_schema
    from donations.models import DonatePage

    call_command("seed_cms")
    call_command("seed_cms")
    assert DonatePage.objects.count() == 2
    en = resolve("/donate")
    assert en["page_type"] == "donate"
    types = [b["type"] for b in en["body"]]
    assert types == [
        "rich_text",
        "goal_progress",
        "upi_donation",
        "timeline",
        "supporters_wall",
        "faq",
    ]
    goal = en["body"][1]["value"]["goals"][0]
    assert goal["current_paise"] == 0  # honest placeholder: nothing claimed as raised
    statuses = [item["status"] for item in en["body"][3]["value"]["items"]]
    assert {"done", "in_progress", "planned"} <= set(statuses)
    card = next(b for b in en["body"] if b["type"] == "upi_donation")
    check_against_schema(card["value"], "UpiDonationBlock")
    hi = resolve("/donate", "hi")
    assert hi["fallback"] is False and hi["title"] == "हमारे लक्ष्य और सहयोग"
    assert next(b for b in hi["body"] if b["type"] == "upi_donation")["value"]["heading"] == (
        "UPI से दान करें"
    )


def test_force_resets_the_donate_page():
    from donations.models import DonatePage

    call_command("seed_cms")
    page = DonatePage.objects.get(locale__language_code="en")
    page.body = []
    page.save_revision().publish()
    call_command("seed_cms", "--force")
    assert any(b["type"] == "upi_donation" for b in resolve("/donate")["body"])


def test_seed_creates_about_in_both_languages_and_links_it_in_the_footer():
    call_command("seed_cms")
    call_command("seed_cms")
    en, hi = resolve("/about"), resolve("/about", "hi")
    assert en["page_type"] == "standard" and en["title"] == "About us"
    assert [b["type"] for b in en["body"]] == ["rich_text", "instructor_spotlight", "cta_banner"]
    assert hi["fallback"] is False and hi["title"] == "हमारे बारे में"
    assert "logo_strip" not in [b["type"] for b in en["body"]]  # never invented partners
    footer = Client().get("/api/v1/cms/site/", {"locale": "hi"}).json()["footer"]
    hrefs = [link["href"] for column in footer["columns"] for link in column["links"]]
    assert "/about" in hrefs and "/donate" in hrefs
