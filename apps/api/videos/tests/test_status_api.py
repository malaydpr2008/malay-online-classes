"""Staff status, upload lookup and retry endpoints (contracts/videos-api.md, FR-003, FR-008)."""

from unittest import mock

import pytest
from wagtail.models import ModelLogEntry

from accounts import roles
from cms.tests.factories import staff_client
from videos.models import Status, VideoAsset

pytestmark = pytest.mark.django_db


@pytest.fixture
def editor():
    return staff_client("editor@x.com", roles.CONTENT_EDITOR)


def test_status_shows_progress_and_duplicates(editor):
    first = VideoAsset.objects.create(title="a", checksum_sha256="f" * 64)
    second = VideoAsset.objects.create(
        title="b", checksum_sha256="f" * 64, status=Status.PROCESSING, progress=42
    )
    body = editor.get(f"/api/v1/videos/{second.pk}/status/").json()
    assert body["status"] == "processing" and body["progress"] == 42
    assert body["duplicate_of"] == first.pk


def test_reviewer_can_read_status_but_not_retry():
    reviewer = staff_client("rev@x.com", roles.REVIEWER)
    video = VideoAsset.objects.create(title="a", status=Status.FAILED, original_path="1/a.mp4")
    assert reviewer.get(f"/api/v1/videos/{video.pk}/status/").status_code == 200
    assert reviewer.post(f"/api/v1/videos/{video.pk}/retry/").status_code == 403


def test_instructor_cannot_read_status():
    instructor = staff_client("ins@x.com", roles.INSTRUCTOR)
    video = VideoAsset.objects.create(title="a")
    assert instructor.get(f"/api/v1/videos/{video.pk}/status/").status_code == 403


def test_lookup_by_upload_id(editor):
    video = VideoAsset.objects.create(title="a", tus_upload_id="up1")
    assert editor.get("/api/v1/videos/uploads/up1/").json()["id"] == video.pk
    assert editor.get("/api/v1/videos/uploads/nope/").status_code == 404


def test_retry_failed_video_is_logged_and_queued(editor, django_capture_on_commit_callbacks):
    video = VideoAsset.objects.create(title="a", status=Status.FAILED, error="bad",
                                      original_path="1/a.mp4")  # fmt: skip
    with (
        mock.patch("videos.tasks.process.delay") as delay,
        django_capture_on_commit_callbacks(execute=True),
    ):
        response = editor.post(f"/api/v1/videos/{video.pk}/retry/")
    assert response.status_code == 202 and response.json()["status"] == "uploaded"
    delay.assert_called_once_with(video.pk)
    assert ModelLogEntry.objects.filter(action="videos.retry", object_id=str(video.pk)).exists()


@pytest.mark.parametrize(
    ("status", "original", "code"),
    [(Status.PROCESSING, "1/a.mp4", "not_retryable"), (Status.FAILED, "", "no_original")],
)
def test_retry_refusals(editor, status, original, code):
    video = VideoAsset.objects.create(title="a", status=status, original_path=original)
    response = editor.post(f"/api/v1/videos/{video.pk}/retry/")
    assert response.status_code == 409 and response.json()["code"] == code
