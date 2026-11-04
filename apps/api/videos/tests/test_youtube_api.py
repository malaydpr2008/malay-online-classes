"""Adding YouTube videos (004 US3-1, FR-002, research R13)."""

import pytest

from accounts import roles
from cms.tests.factories import staff_client
from videos.models import Provider, Status, VideoAsset

pytestmark = pytest.mark.django_db
URL = "/api/v1/videos/youtube/"


def post(client, url="https://youtu.be/dQw4w9WgXcQ", **extra):
    body = {"url": url, "title": "Talk", "duration_seconds": 212, **extra}
    return client.post(URL, body, content_type="application/json")


@pytest.mark.parametrize(
    "link",
    [
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=10",
        "https://youtu.be/dQw4w9WgXcQ",
        "https://www.youtube.com/embed/dQw4w9WgXcQ",
        "https://www.youtube.com/shorts/dQw4w9WgXcQ",
        "https://www.youtube.com/live/dQw4w9WgXcQ",
        "https://m.youtube.com/watch?v=dQw4w9WgXcQ",
    ],
)
def test_every_link_form_creates_a_ready_asset(link):
    response = post(staff_client("ed@x.com", roles.CONTENT_EDITOR), link)
    assert response.status_code == 201, response.content
    video = VideoAsset.objects.get(pk=response.json()["id"])
    assert (video.provider, video.youtube_id, video.status) == (
        Provider.YOUTUBE, "dQw4w9WgXcQ", Status.READY,
    )  # fmt: skip
    assert video.duration_seconds == 212 and video.is_playable


def test_other_links_are_refused():
    response = post(staff_client("ed@x.com", roles.CONTENT_EDITOR), "https://vimeo.com/123")
    assert response.status_code == 400 and response.json()["code"] == "invalid_youtube_url"
    assert not VideoAsset.objects.exists()


def test_reviewers_cannot_add():
    assert post(staff_client("rev@x.com", roles.REVIEWER)).status_code == 403
