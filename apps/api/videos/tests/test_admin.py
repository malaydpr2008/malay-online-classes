"""Video library admin: list, upload and YouTube pages, edit rules, guarded delete (US1, US3)."""

import pytest

from accounts import roles
from cms.tests.factories import staff_client
from videos.models import Provider, Status, VideoAsset

pytestmark = pytest.mark.django_db
BASE = "/cms-admin/snippets/videos/videoasset/"


@pytest.fixture
def editor():
    return staff_client("editor@x.com", roles.CONTENT_EDITOR)


def ready_self(**kwargs):
    return VideoAsset.objects.create(title="Lecture", status=Status.READY, stream_path="videos/t",
                                     duration_seconds=60, **kwargs)  # fmt: skip


def test_list_shows_status_for_editor_and_reviewer(editor):
    ready_self()
    VideoAsset.objects.create(title="Pending upload")
    page = editor.get(BASE)
    assert page.status_code == 200
    html = page.content.decode()
    assert "Lecture" in html and "Pending upload" in html and "Ready" in html
    reviewer = staff_client("rev@x.com", roles.REVIEWER)
    assert reviewer.get(BASE).status_code == 200


def test_upload_page_for_editors_only(editor):
    page = editor.get(f"{BASE}add/")
    assert page.status_code == 200
    html = page.content.decode()
    assert 'data-testid="video-upload"' in html and "videos/tus.min.js" in html
    reviewer = staff_client("rev@x.com", roles.REVIEWER)
    assert reviewer.get(f"{BASE}add/").status_code in (302, 403)


def test_replace_page_targets_the_asset(editor):
    video = ready_self()
    html = editor.get(f"{BASE}add/?asset={video.pk}").content.decode()
    assert f"upload-tickets/?asset={video.pk}" in html


def test_add_youtube_video(editor):
    response = editor.post(f"{BASE}youtube/", {
        "url": "https://youtu.be/dQw4w9WgXcQ", "title": "Talk", "duration_seconds": "212",
    })  # fmt: skip
    assert response.status_code == 302
    video = VideoAsset.objects.get()
    assert (video.provider, video.youtube_id, video.status) == ("youtube", "dQw4w9WgXcQ", "ready")


def test_add_youtube_refuses_other_links(editor):
    response = editor.post(f"{BASE}youtube/", {
        "url": "https://vimeo.com/1", "title": "x", "duration_seconds": "5",
    })  # fmt: skip
    assert response.status_code == 200 and not VideoAsset.objects.exists()
    assert "Enter a YouTube video link" in response.content.decode()


def edit(client, video, **changes):
    data = {"title": video.title, "provider": video.provider, "youtube_id": "",
            "duration_seconds": video.duration_seconds or "", "poster": ""}  # fmt: skip
    data.update(changes)
    return client.post(f"{BASE}edit/{video.pk}/", data)


def test_switch_to_youtube_needs_a_link(editor):
    video = ready_self()
    assert edit(editor, video, provider="youtube").status_code == 200  # form error
    video.refresh_from_db()
    assert video.provider == Provider.SELF
    response = edit(editor, video, provider="youtube", youtube_id="https://youtu.be/dQw4w9WgXcQ")
    assert response.status_code == 302
    video.refresh_from_db()
    assert video.provider == Provider.YOUTUBE and video.youtube_id == "dQw4w9WgXcQ"


def test_self_hosted_needs_a_processed_upload(editor):
    video = VideoAsset.objects.create(title="YT", provider=Provider.YOUTUBE,
                                      youtube_id="dQw4w9WgXcQ", status=Status.READY,
                                      duration_seconds=10)  # fmt: skip
    response = edit(editor, video, provider="self", youtube_id="https://youtu.be/dQw4w9WgXcQ")
    assert response.status_code == 200
    assert "available once the uploaded file is ready" in response.content.decode()


def test_edit_page_shows_live_status(editor):
    video = VideoAsset.objects.create(title="x", status=Status.PROCESSING, progress=30,
                                      original_path="1/x.mp4")  # fmt: skip
    html = editor.get(f"{BASE}edit/{video.pk}/").content.decode()
    assert f"/api/v1/videos/{video.pk}/status/" in html and "30 %" in html


def test_admin_deletes_unused_video_editor_cannot(editor):
    video = ready_self()
    assert editor.post(f"{BASE}delete/{video.pk}/").status_code in (302, 403)
    assert VideoAsset.objects.filter(pk=video.pk).exists()
    admin = staff_client("admin@x.com", roles.ADMIN)
    assert admin.post(f"{BASE}delete/{video.pk}/").status_code == 302
    assert not VideoAsset.objects.filter(pk=video.pk).exists()


def test_video_in_use_cannot_be_deleted():
    from courses.models import ChapterPage
    from courses.tests.factories import course, site, video_lesson

    site()
    chapter = ChapterPage.objects.child_of(course(chapters=1, lessons=1)).first()
    video = ready_self()
    video_lesson(chapter, video)
    admin = staff_client("admin2@x.com", roles.ADMIN)
    admin.post(f"{BASE}delete/{video.pk}/")
    assert VideoAsset.objects.filter(pk=video.pk).exists()
