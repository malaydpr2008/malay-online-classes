"""Dashboard quick actions (slice 018c US4, FR-014..FR-016, SC-005): each role sees exactly the
forms it may open, every shown action opens its form, and a missing section hides its action."""

from __future__ import annotations

from typing import Any

import pytest

from accounts import roles
from blog.tests.factories import blog_site
from cms.tests.factories import staff_client
from courses.models import CoursesIndexPage
from workspace import quick_actions

pytestmark = pytest.mark.django_db

ALL = ["article-en", "article-hi", "page", "course", "video-upload", "video-youtube"]
ADMIN = [*ALL, "telegram-post", "telegram-event"]  # slices 021 and 022
EXPECTED = {
    roles.SUPER_ADMIN: ADMIN,
    roles.ADMIN: ADMIN,
    roles.CONTENT_EDITOR: ALL,
    roles.REVIEWER: [],
    roles.WRITER: ["article-en", "article-hi"],
}
LABELS = {
    "article-en": "New article (English)",
    "article-hi": "New article (Hindi)",
    "page": "New page",
    "course": "New course",
    "video-upload": "Upload video",
    "video-youtube": "Add YouTube video",
    "telegram-post": "New Telegram post",
    "telegram-event": "New event",
}


@pytest.fixture
def pages() -> dict[str, Any]:
    return blog_site()


def _client(role: str) -> Any:
    return staff_client(f"quick-{role.replace(' ', '').lower()}@example.com", role)


def _shown(client: Any) -> list[str]:
    request = client.get("/cms-admin/").wsgi_request
    return [action.key for action in quick_actions.shown(request)]


@pytest.mark.parametrize("role", list(EXPECTED))
def test_each_role_sees_exactly_what_it_may_open(pages: Any, role: str) -> None:
    client = _client(role)
    request = client.get("/cms-admin/").wsgi_request
    shown = quick_actions.shown(request)
    assert [action.key for action in shown] == EXPECTED[role]
    dashboard = client.get("/cms-admin/").content.decode()
    for key, label in LABELS.items():
        assert (f'data-testid="quick-{key}"' in dashboard) == (key in EXPECTED[role]), key
        if key in EXPECTED[role]:
            assert label in dashboard
    assert ('data-testid="workspace-quick-actions"' in dashboard) == bool(EXPECTED[role])
    for action in shown:
        response = client.get(action.url, follow=True)
        assert response.status_code == 200, (role, action.key, response.redirect_chain)
        assert response.redirect_chain == [] or action.key.startswith("article"), action.key


def test_a_missing_section_hides_its_action(pages: Any) -> None:
    client = _client(roles.ADMIN)
    pages["blog_hi"].delete()
    CoursesIndexPage.objects.filter(locale__language_code="en").delete()
    assert _shown(client) == [
        "article-en",
        "page",
        "video-upload",
        "video-youtube",
        "telegram-post",
        "telegram-event",
    ]


def test_a_draft_blog_keeps_new_article(pages: Any) -> None:
    pages["blog"].unpublish()
    assert "article-en" in _shown(_client(roles.WRITER))
