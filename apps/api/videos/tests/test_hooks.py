"""tusd v2 HTTP hooks (R2/R3): pre-create checks the ticket; post-finish creates the asset."""

from unittest import mock

import pytest
from django.test import Client

from accounts.tests.test_admin_2fa import make_user
from videos import tickets
from videos.models import Provider, Status, VideoAsset

pytestmark = pytest.mark.django_db
HOOK = "/api/v1/internal/uploads/hook/?token=test-hook-secret"


def event(kind, *, ticket="", size=1000, upload_id="", filename="lecture.mp4"):
    """The JSON tusd v2 sends to an HTTP hook (trimmed to the fields we read)."""
    return {
        "Type": kind,
        "Event": {
            "Upload": {
                "ID": upload_id,
                "Size": size,
                "Offset": size if kind == "post-finish" else 0,
                "MetaData": {"filename": filename, "filetype": "video/mp4", "ticket": ticket},
                "Storage": {"Type": "filestore", "Path": f"/srv/uploads/{upload_id}"},
            },
            "HTTPRequest": {"Method": "POST", "URI": "/uploads/", "Header": {}},
        },
    }


def call(payload):
    return Client().post(HOOK, payload, content_type="application/json").json()


@pytest.fixture
def editor():
    return make_user("editor@x.com", role="Content Editor")[0]


def test_pre_create_accepts_a_valid_ticket(editor):
    ticket = tickets.issue(user_id=editor.pk, max_bytes=5000)
    assert call(event("pre-create", ticket=ticket, size=5000)) == {}


@pytest.mark.parametrize(
    ("make_ticket", "size", "filename", "status"),
    [
        (lambda u: "", 10, "a.mp4", 403),
        (lambda u: tickets.issue(user_id=u, max_bytes=10) + "x", 10, "a.mp4", 403),
        (lambda u: tickets.issue(user_id=u, max_bytes=10), 11, "a.mp4", 413),
        (lambda u: tickets.issue(user_id=u, max_bytes=10), 10, "a.exe", 415),
        (lambda u: tickets.issue(user_id=u, max_bytes=10**12), 10**12, "a.mp4", 413),  # > 5 GB
    ],
)
def test_pre_create_rejections(editor, make_ticket, size, filename, status):
    body = call(event("pre-create", ticket=make_ticket(editor.pk), size=size, filename=filename))
    assert body["RejectUpload"] is True and body["HTTPResponse"]["StatusCode"] == status


def test_pre_create_rejects_users_who_lost_permission(editor):
    ticket = tickets.issue(user_id=editor.pk, max_bytes=10)
    editor.groups.clear()
    assert call(event("pre-create", ticket=ticket, size=10))["RejectUpload"] is True


def finish(editor, volumes, upload_id="abc123", asset_id=None):
    (volumes["uploads"] / upload_id).write_bytes(b"x" * 10)
    (volumes["uploads"] / f"{upload_id}.info").write_text("{}")
    ticket = tickets.issue(user_id=editor.pk, max_bytes=10, asset_id=asset_id)
    with mock.patch("videos.tasks.process.delay") as delay:
        assert call(event("post-finish", ticket=ticket, size=10, upload_id=upload_id)) == {}
    return delay


def test_post_finish_creates_asset_and_moves_original(
    editor, volumes, django_capture_on_commit_callbacks
):
    with (
        mock.patch("videos.tasks.process.delay") as delay,
        django_capture_on_commit_callbacks(execute=True),
    ):
        finish(editor, volumes)
    video = VideoAsset.objects.get()
    assert video.status == Status.UPLOADED and video.created_by == editor
    assert video.title == "lecture" and video.original_name == "lecture.mp4"
    assert video.size_bytes == 10 and video.tus_upload_id == "abc123"
    assert (volumes["originals"] / video.original_path).read_bytes() == b"x" * 10
    assert not (volumes["uploads"] / "abc123").exists()
    assert not (volumes["uploads"] / "abc123.info").exists()
    delay.assert_called_once_with(video.pk)


def test_post_finish_is_idempotent(editor, volumes):
    finish(editor, volumes)
    finish(editor, volumes)  # tusd retries a hook it thinks failed
    assert VideoAsset.objects.count() == 1


def test_post_finish_replaces_the_original_of_an_existing_youtube_asset(editor, volumes):
    video = VideoAsset.objects.create(title="YT", provider=Provider.YOUTUBE,
                                      youtube_id="dQw4w9WgXcQ", status=Status.READY,
                                      duration_seconds=10)  # fmt: skip
    finish(editor, volumes, asset_id=video.pk)
    video.refresh_from_db()
    assert VideoAsset.objects.count() == 1 and video.original_path
    assert video.provider == Provider.YOUTUBE and video.is_playable  # still plays from YouTube


def test_upload_id_cannot_escape_the_upload_folder(editor, volumes):
    ticket = tickets.issue(user_id=editor.pk, max_bytes=10)
    body = call(event("post-finish", ticket=ticket, size=10, upload_id="../../etc/passwd"))
    assert body["RejectUpload"] is True and not VideoAsset.objects.exists()


def test_hook_needs_the_secret():
    response = Client().post("/api/v1/internal/uploads/hook/", {}, content_type="application/json")
    assert response.status_code == 403
