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
        "faq",
    ]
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
