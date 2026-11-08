"""Admin pages: permissions, link form, actions (FR-015, FR-016, FR-023; contracts/site-api.md)."""

import pytest

from accounts import roles
from cms.tests.factories import staff_client
from ytsync import services
from ytsync.models import ItemState, PlaylistLink, SyncedItem

from .factories import PL, make_link, run

BASE = "/cms-admin/youtube-sync/"
pytestmark = pytest.mark.django_db


@pytest.fixture
def editor_client(series):
    return staff_client("editor@x.com", roles.CONTENT_EDITOR)


@pytest.mark.parametrize("role", [roles.CONTENT_EDITOR, roles.REVIEWER, roles.ADMIN])
def test_staff_roles_see_the_page(series, chapter, role):
    link = make_link(chapter=chapter)
    run(link)
    client = staff_client(f"{role.replace(' ', '').lower()}@x.com", role)
    page = client.get(BASE)
    assert page.status_code == 200
    html = page.content.decode()
    assert "Physics on YouTube" in html and "Units used today" in html
    assert client.get(f"{BASE}{link.pk}/").status_code == 200


def test_instructor_is_refused(series):
    client = staff_client("inst@x.com", roles.INSTRUCTOR)
    response = client.get(BASE)
    assert response.status_code in (302, 403)


def test_anonymous_is_sent_to_login(client, series):
    assert client.get(BASE).status_code == 302


def test_key_is_never_rendered(series, editor_client, settings):
    settings.YOUTUBE_FIXTURES = False
    settings.YOUTUBE_API_KEY = "AIzaSECRET-never-show"
    html = editor_client.get(BASE).content.decode()
    assert "AIzaSECRET" not in html and "Key set" in html


def test_no_key_turns_linking_off(series, editor_client, settings):
    settings.YOUTUBE_FIXTURES = False
    settings.YOUTUBE_API_KEY = ""
    html = editor_client.get(BASE).content.decode()
    assert "No YouTube key set" in html and "Link a playlist</a>" not in html


def test_link_form_links_and_redirects(series, chapter, editor_client):
    response = editor_client.post(
        f"{BASE}link/",
        {"url": f"https://www.youtube.com/playlist?list={PL}", "chapter": chapter.pk},
    )
    link = PlaylistLink.objects.get()
    assert response.status_code == 302 and response["Location"].endswith(f"/{link.pk}/")


def test_link_form_shows_rule_errors(series, chapter, editor_client):
    response = editor_client.post(
        f"{BASE}link/", {"url": "https://example.com", "chapter": chapter.pk}
    )
    assert response.status_code == 200
    assert "Enter a YouTube playlist link" in response.content.decode()
    response = editor_client.post(
        f"{BASE}link/", {"url": f"https://youtube.com/playlist?list={PL}"}
    )
    assert "Choose either a whole course or one chapter" in response.content.decode()


def test_sync_now_is_limited_to_once_a_minute(series, chapter, editor_client):
    link = make_link(chapter=chapter)
    first = editor_client.post(f"{BASE}{link.pk}/sync/", follow=True)
    assert "Syncing" in first.content.decode()
    second = editor_client.post(f"{BASE}{link.pk}/sync/", follow=True)
    assert "less than a minute ago" in second.content.decode()


def test_unlink_confirm_and_post(series, chapter, editor_client):
    link = make_link(chapter=chapter)
    run(link)
    assert "stay on the website" in editor_client.get(f"{BASE}{link.pk}/unlink/").content.decode()
    response = editor_client.post(f"{BASE}{link.pk}/unlink/")
    assert response.status_code == 302 and not PlaylistLink.objects.exists()


def test_keep_and_bring_back_actions(series, chapter, editor_client):
    link = make_link(chapter=chapter)
    run(link)
    run(link, "v4")
    left = SyncedItem.objects.get(youtube_id="mocvid00003")
    assert left.state == ItemState.LEFT
    html = editor_client.get(f"{BASE}{link.pk}/").content.decode()
    assert "Keep on the website" in html
    editor_client.post(f"{BASE}items/{left.pk}/keep/")
    left.refresh_from_db()
    assert left.state == ItemState.KEPT
    gone = SyncedItem.objects.get(youtube_id="mocvid00001")
    assert gone.lesson is not None
    gone.lesson.delete()
    gone.refresh_from_db()
    assert gone.state == ItemState.DELETED_ON_SITE
    editor_client.post(f"{BASE}items/{gone.pk}/bring-back/")
    gone.refresh_from_db()
    assert gone.state == ItemState.PRESENT


def test_menu_item_only_for_permitted(series, editor_client):
    assert "YouTube sync" in editor_client.get("/cms-admin/").content.decode()


def test_synced_lesson_fields_are_read_only(series, chapter, editor_client):
    link = make_link(chapter=chapter)
    run(link)
    item = SyncedItem.objects.get(youtube_id="mocvid00001")
    html = editor_client.get(f"/cms-admin/pages/{item.lesson_id}/edit/").content.decode()
    assert 'data-testid="synced-lesson"' in html and "Physics on YouTube" in html
    assert "Managed by YouTube; edit it on YouTube." in html
    edit = editor_client.get(f"/cms-admin/snippets/videos/videoasset/edit/{item.video_id}/")
    assert edit.status_code == 200
    assert edit.context["form"].fields["poster"].disabled  # YouTube's thumbnail (ADR-0012)


def test_unsynced_lesson_is_editable(series, chapter, editor_client):
    link = make_link(chapter=chapter)
    run(link)
    item = SyncedItem.objects.get(youtube_id="mocvid00001")
    services.unlink(link, user=None)
    html = editor_client.get(f"/cms-admin/pages/{item.lesson_id}/edit/").content.decode()
    assert 'data-testid="synced-lesson"' not in html
    assert "Managed by YouTube; edit it on YouTube." not in html
