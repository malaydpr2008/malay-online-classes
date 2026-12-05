"""FR-016 / FR-023: resolve by canonical path + language, with English fallback."""

import pytest
from django.test import Client

from .factories import build_site

pytestmark = pytest.mark.django_db
URL = "/api/v1/cms/pages/resolve/"


def resolve(path: str, locale: str = "en"):
    return Client().get(URL, {"path": path, "locale": locale})


def test_home_in_english_and_hindi():
    build_site()
    en = resolve("/").json()
    assert en["page_type"] == "home" and en["path"] == "/" and en["fallback"] is False
    assert en["body"][0]["type"] == "hero"
    assert en["body"][0]["value"]["title"] == "Learn for free"
    assert en["body"][0]["value"]["primary_cta"] == {
        "link": {"label": "Browse", "href": "/courses", "external": False},
        # stored as a pre-018a "primary" button: read as solid, large, with an arrow
        "style": "solid",
        "size": "lg",
        "icon": "arrow-right",
    }
    assert en["body"][0]["value"]["secondary_cta"] is None
    assert en["body"][0]["value"]["image"] is None
    hi = resolve("/", "hi").json()
    assert hi["locale"] == hi["content_locale"] == "hi"
    assert hi["body"][0]["value"]["title"] == "मुफ़्त में सीखें"
    assert {t["locale"] for t in hi["translations"]} == {"en", "hi"}


@pytest.mark.parametrize("path", ["/about", "about", "/about/", "//about//"])
def test_paths_are_normalised(path):
    build_site()
    assert resolve(path).json()["path"] == "/about"


def test_missing_translation_falls_back_to_english():
    build_site()
    data = resolve("/about", "hi").json()
    assert data["fallback"] is True
    assert data["locale"] == "hi" and data["content_locale"] == "en"
    assert data["title"] == "About"
    assert data["translations"] == [{"locale": "en", "path": "/about"}]


def test_nested_legal_page_has_version():
    build_site()
    data = resolve("/legal/privacy", "hi").json()
    assert data["page_type"] == "legal" and data["title"] == "गोपनीयता"
    assert data["legal"]["version"] == "0.1"


def test_unknown_or_unpublished_paths_are_404():
    site = build_site()
    assert resolve("/nope").status_code == 404
    site["about"].unpublish()
    assert resolve("/about").status_code == 404


def test_invalid_locale_is_400():
    build_site()
    assert resolve("/", "fr").status_code == 400


def test_paths_list():
    build_site()
    data = Client().get("/api/v1/cms/pages/paths/").json()
    by_path = {item["path"]: item for item in data}
    assert set(by_path) == {"/", "/about", "/legal", "/legal/privacy"}
    assert by_path["/"]["locales"] == ["en", "hi"]
    assert by_path["/about"]["locales"] == ["en"]
    assert by_path["/legal/privacy"]["page_type"] == "legal"
