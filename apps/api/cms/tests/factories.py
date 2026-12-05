"""Small builders for CMS tests (raw StreamField data, page trees, staff clients)."""

from __future__ import annotations

from typing import Any

from django.test import Client
from wagtail.models import Page

from accounts.tests.test_admin_2fa import headless_login, make_user
from cms.models import HomePage, LegalPage, StandardPage
from cms.site_setup import ensure_home, ensure_translation

OPTIONS = {
    "theme": "default",
    "spacing": "md",
    "width": "default",
    "anchor_id": "",
    "visible_on": "all",
}


def link(label: str = "", url: str = "", page: int | None = None) -> dict[str, Any]:
    return {"label": label, "page": page, "url": url, "whatsapp": False}


def cta(label: str = "", url: str = "", style: str = "primary") -> dict[str, Any]:
    """A button as stored before slice 018a (legacy style values are read as today's look)."""
    return {"link": link(label, url), "style": style}


def hero(title: str = "Learn for free", **extra: Any) -> dict[str, Any]:
    value = {
        "variant": "gradient-mesh",
        "eyebrow": "Free",
        "title": title,
        "subtitle": "Courses in English and Hindi",
        "primary_cta": cta("Browse", "/courses"),
        "secondary_cta": cta(),
        "image": {"image": None, "alt": "", "decorative": False},
        "options": OPTIONS,
    }
    return {"type": "hero", "value": {**value, **extra}}


def rich_text(html: str) -> dict[str, Any]:
    return {"type": "rich_text", "value": {"body": html, "options": OPTIONS}}


def build_site(home_title: str = "Learn for free") -> dict[str, Page]:
    """English home (site root) + Hindi home + /about (en only) + /legal/privacy (en + hi)."""
    home = ensure_home("Home", [hero(home_title)])
    hi_home = ensure_translation(home, "hi", title="होम", body=[hero("मुफ़्त में सीखें")])
    about = StandardPage(title="About", slug="about", body=[rich_text("<p>About us</p>")])
    home.add_child(instance=about)
    about.save_revision().publish()
    legal = StandardPage(title="Legal", slug="legal")
    home.add_child(instance=legal)
    legal.save_revision().publish()
    privacy = LegalPage(
        title="Privacy", slug="privacy", version="0.1", body=[rich_text("<p>Privacy</p>")]
    )
    legal.add_child(instance=privacy)
    privacy.save_revision().publish()
    ensure_translation(legal, "hi", title="कानूनी")
    hi_privacy = ensure_translation(privacy, "hi", title="गोपनीयता")
    return {
        "home": home,
        "hi_home": hi_home,
        "about": about,
        "privacy": privacy,
        "hi_privacy": hi_privacy,
    }


def staff_client(email: str, role: str) -> Client:
    """A client signed in through the website with TOTP (MFA used this session)."""
    _, secret = make_user(email, totp=True, role=role)
    client = Client()
    headless_login(client, email, secret)
    return client


__all__ = ["HomePage", "build_site", "cta", "hero", "link", "rich_text", "staff_client"]
