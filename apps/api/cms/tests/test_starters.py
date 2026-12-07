"""Page templates (slice 018c US1, FR-003..FR-005, research R2): every template is valid unchanged,
in both languages, uses only standard-page blocks and renders through the API once published."""

from __future__ import annotations

from typing import Any

import pytest
from django.test import Client
from wagtail.models import Locale

from cms import starters
from cms.blocks import PageBodyBlock
from cms.models import StandardPage

from .factories import build_site

TEMPLATES = [key for key, _label in starters.CHOICES if key]
ORDER = {
    "about": [
        "hero",
        "rich_text",
        "feature_grid",
        "instructor_spotlight",
        "timeline",
        "testimonials",
        "cta_banner",
    ],
    "contact": ["heading", "contact_map", "faq", "cta_banner"],
    "subject": ["hero", "course_carousel", "path_showcase", "qa_highlights", "faq", "cta_banner"],
    "campaign": ["hero", "section", "feature_grid", "stats", "testimonials", "faq", "button_row"],
}


def test_both_languages_have_every_text() -> None:
    assert starters.TEXTS["en"].keys() == starters.TEXTS["hi"].keys()


def test_the_compositions_are_the_researched_ones() -> None:
    assert set(TEMPLATES) == set(ORDER)
    for key in TEMPLATES:
        assert [block["type"] for block in starters.body(key, "en")] == ORDER[key]


def test_blocks_belong_to_a_standard_page() -> None:
    allowed = set(PageBodyBlock().child_blocks)
    for key in TEMPLATES:
        assert {block["type"] for block in starters.body(key, "en")} <= allowed


def test_an_empty_choice_is_an_empty_page() -> None:
    assert starters.body("", "en") == []
    assert starters.body("unknown", "hi") == []


@pytest.mark.django_db
@pytest.mark.parametrize("language", ["en", "hi"])
@pytest.mark.parametrize("key", TEMPLATES)
def test_every_template_passes_full_validation(key: str, language: str) -> None:
    stream = PageBodyBlock()
    stream.clean(stream.to_python(starters.body(key, language)))  # raises on any error


@pytest.mark.django_db
@pytest.mark.parametrize("language", ["en", "hi"])
@pytest.mark.parametrize("key", TEMPLATES)
def test_a_published_template_renders(key: str, language: str) -> None:
    """Hindi paths follow the English tree: the Hindi version translates an English page."""
    site = build_site()
    page = StandardPage(title=f"From {key}", slug=f"from-{key}", body=starters.body(key, "en"))
    site["home"].add_child(instance=page)
    page.save_revision().publish()
    if language == "hi":
        hindi = page.copy_for_translation(Locale.objects.get(language_code="hi")).specific
        hindi.body = starters.body(key, "hi")
        hindi.save_revision().publish()
    response: Any = Client().get(
        "/api/v1/cms/pages/resolve/", {"path": f"/from-{key}", "locale": language}
    )
    assert response.status_code == 200, response.content[:300]
    data = response.json()
    assert data["content_locale"] == language
    assert len(data["body"]) >= 3
