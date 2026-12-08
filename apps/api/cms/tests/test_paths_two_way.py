"""CMS pages in either language (slice 018d US1, FR-001..FR-003, FR-010)."""

from __future__ import annotations

import pytest
from django.test import Client

from core.tests import language_fixtures as build
from sharing.sitemap import pages_section

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _site():
    build.ensure_site()


def resolve(path, locale):
    return Client().get("/api/v1/cms/pages/resolve/", {"path": path, "locale": locale})


def test_hindi_only_page_answers_in_both_languages():
    build.hindi_only_page()
    english = resolve("/hindi-sample", "en")
    assert english.status_code == 200
    data = english.json()
    assert (data["content_locale"], data["fallback"]) == ("hi", True)
    assert data["path"] == "/hindi-sample"
    assert [t["locale"] for t in data["translations"]] == ["hi"]

    hindi = resolve("/hindi-sample", "hi").json()
    assert (hindi["content_locale"], hindi["fallback"]) == ("hi", False)


def test_english_only_page_falls_back_for_hindi_readers():
    build.english_only_page()
    data = resolve("/english-sample", "hi").json()
    assert (data["content_locale"], data["fallback"]) == ("en", True)
    assert [t["locale"] for t in data["translations"]] == ["en"]


def test_hindi_page_under_a_differently_named_hindi_parent():
    build.hindi_page_under_renamed_parent()
    assert resolve("/resources/worksheets", "en").status_code == 200
    assert resolve("/sansadhan/worksheets", "hi").status_code == 404


def test_page_under_an_unpublished_hindi_parent_is_not_public():
    page = build.hindi_page_under_renamed_parent()
    page.get_parent().unpublish()
    assert resolve("/resources/worksheets", "en").status_code == 404
    assert resolve("/resources/worksheets", "hi").status_code == 404


def test_english_unpublished_hindi_live_is_served_both_ways():
    page = build.standard_page("en", "notes", "Notes")
    build.ensure_translation(page, "hi", title="नोट्स")
    page.unpublish()
    data = resolve("/notes", "en").json()
    assert (data["content_locale"], data["fallback"]) == ("hi", True)


def test_paths_list_and_sitemap_hold_one_language_pages():
    build.hindi_only_page()
    build.english_only_page()
    listed = {
        row["path"]: row["locales"] for row in Client().get("/api/v1/cms/pages/paths/").json()
    }
    assert listed["/hindi-sample"] == ["hi"]
    assert listed["/english-sample"] == ["en"]
    entries = {entry["path"]: entry["locales"] for entry in pages_section()}
    assert entries["/hindi-sample"] == ["hi"]
    assert entries["/english-sample"] == ["en"]
    assert entries["/"] == ["en", "hi"]
