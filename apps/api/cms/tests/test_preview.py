"""US3 / FR-021 / SC-006: previews show unsaved drafts; expired or forged links never do."""

import time
from unittest import mock

import pytest
from django.test import Client, RequestFactory

from .factories import build_site, hero

pytestmark = pytest.mark.django_db
URL = "/api/v1/cms/preview/"


def draft_preview(page, title: str) -> str:
    """What Wagtail's preview does: an unsaved, in-memory edit → a PagePreview with a token."""
    page.body = [hero(title)]
    return page.create_page_preview().token


def get(content_type: str, token: str):
    return Client().get(URL, {"content_type": content_type, "token": token})


def test_draft_is_rendered_and_never_cached():
    home = build_site()["home"]
    token = draft_preview(home, "Unsaved headline")
    response = get("cms.homepage", token)
    assert response.status_code == 200
    assert response["Cache-Control"] == "no-store"
    data = response.json()
    assert data["kind"] == "page"
    data = data["page"]
    assert data["body"][0]["value"]["title"] == "Unsaved headline"
    assert data["path"] == "/" and data["locale"] == "en"
    # the public page is unchanged
    public = Client().get("/api/v1/cms/pages/resolve/", {"path": "/"}).json()
    assert public["body"][0]["value"]["title"] == "Learn for free"


def test_hindi_draft_previews_in_hindi():
    hi_home = build_site()["hi_home"]
    token = draft_preview(hi_home, "नया शीर्षक")
    data = get("cms.homepage", token).json()["page"]
    assert data["locale"] == "hi" and data["body"][0]["value"]["title"] == "नया शीर्षक"


def test_expired_token_is_refused():
    home = build_site()["home"]
    token = draft_preview(home, "Old draft")
    with mock.patch("time.time", return_value=time.time() + 3601):
        response = get("cms.homepage", token)
    assert response.status_code == 404
    assert response.json()["detail"] == "preview_expired"


@pytest.mark.parametrize(
    ("content_type", "token"),
    [
        ("cms.homepage", "forged:token"),
        ("cms.standardpage", None),
        ("nope.model", None),
        ("cms", None),
    ],
)
def test_forged_or_mismatched_previews_are_refused(content_type, token):
    home = build_site()["home"]
    real = draft_preview(home, "Secret draft")
    response = get(content_type, token or real)
    assert response.status_code == 404
    assert "Secret draft" not in response.content.decode()


def test_preview_url_is_relative_and_locale_prefixed():
    site = build_site()
    request = RequestFactory().get("/cms-admin/")
    en_url = site["home"].get_preview_url(request, "t0k")
    hi_url = site["hi_home"].get_preview_url(request, "t0k")
    assert en_url == "/cms-preview?content_type=cms.homepage&token=t0k"
    assert hi_url == "/hi/cms-preview?content_type=cms.homepage&token=t0k"
