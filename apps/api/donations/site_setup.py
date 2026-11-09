"""The Donate page (research R1), shared by `seed_cms`, `seed_donations` and the tests."""

from __future__ import annotations

from typing import Any

from django.db import transaction
from wagtail.models import Locale

from cms.models import HomePage
from cms.paths import DEFAULT_LANGUAGE
from cms.site_setup import ensure_translation

from .models import DONATE_SLUG, DonatePage

TITLES = {"en": "Our goals & donate", "hi": "हमारे लक्ष्य और सहयोग"}


@transaction.atomic
def ensure_donate_page(bodies: dict[str, Any] | None = None) -> DonatePage:
    """The live English Donate page under the English home, plus live translations.

    `bodies` ({language: StreamField raw data}) is used only when a page is created; existing pages
    keep the Editor's content.
    """
    bodies = bodies or {}
    page = DonatePage.objects.filter(locale__language_code=DEFAULT_LANGUAGE).first()
    if page is None:
        home = HomePage.objects.get(locale__language_code=DEFAULT_LANGUAGE)
        page = DonatePage(title=TITLES["en"], slug=DONATE_SLUG, body=bodies.get("en", []))
        home.add_child(instance=page)
        page.save_revision().publish()
    for locale in Locale.objects.exclude(language_code=DEFAULT_LANGUAGE):
        language = locale.language_code
        if HomePage.objects.filter(locale=locale).exists():
            fields: dict[str, Any] = {"title": TITLES.get(language, TITLES["en"])}
            if language in bodies:
                fields["body"] = bodies[language]
            ensure_translation(page, language, **fields)
    return page
