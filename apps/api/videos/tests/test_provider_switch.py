"""Provider switch and "Replace with upload" (004 US3-4, FR-012, FR-012a, research R12)."""

from unittest import mock

import pytest
from django.test import Client
from wagtail.models import ModelLogEntry

from accounts.tests.test_admin_2fa import make_user
from courses.models import ChapterPage
from courses.tests.factories import course, site, video_lesson
from videos import services
from videos.models import Provider, Status, VideoAsset

pytestmark = pytest.mark.django_db


@pytest.fixture
def youtube_lesson():
    site()
    chapter = ChapterPage.objects.child_of(course(chapters=1, lessons=1)).first()
    video = VideoAsset.objects.create(
        title="Talk", provider=Provider.YOUTUBE, youtube_id="dQw4w9WgXcQ", status=Status.READY,
        duration_seconds=120,
    )  # fmt: skip
    video_lesson(chapter, video, slug="talk")
    return video


def playable():
    body = Client().get("/api/v1/courses/algebra-basics/lessons/talk/").json()
    return body["lesson"]["video"]


def test_switching_needs_the_target_to_be_available(youtube_lesson):
    user = make_user("editor@x.com")[0]
    with pytest.raises(ValueError, match="not available"):
        services.switch_provider(youtube_lesson, Provider.SELF, user=user)
    assert playable()["provider"] == "youtube"


def test_switch_reaches_every_lesson_logs_and_refreshes_the_site(youtube_lesson):
    user = make_user("editor@x.com")[0]
    # the original was uploaded onto the YouTube asset and processed (FR-012a)
    youtube_lesson.original_path = f"{youtube_lesson.pk}/talk.mp4"
    youtube_lesson.stream_path = "videos/newtoken"
    youtube_lesson.save()
    assert playable()["provider"] == "youtube"  # still YouTube until someone switches
    with mock.patch("videos.signals.revalidate.schedule") as schedule:
        services.switch_provider(youtube_lesson, Provider.SELF, user=user)
    schedule.assert_called()
    video = playable()
    assert video["provider"] == "self" and video["hls_url"] == "/media/videos/newtoken/master.m3u8"
    assert video["youtube_id"] is None
    entry = ModelLogEntry.objects.get(
        action="videos.provider_switch", object_id=str(youtube_lesson.pk)
    )
    assert entry.data == {"provider": "self"}


def test_replacing_with_an_upload_keeps_playing_from_youtube(youtube_lesson, volumes):
    from videos import hooks, tickets

    editor = make_user("ed@x.com", role="Content Editor")[0]
    (volumes["uploads"] / "up9").write_bytes(b"x" * 10)
    upload = {"ID": "up9", "Size": 10, "MetaData": {
        "filename": "talk.mp4", "ticket": tickets.issue(user_id=editor.pk, max_bytes=10,
                                                         asset_id=youtube_lesson.pk)}}  # fmt: skip
    with mock.patch("videos.tasks.process.delay"):
        assert hooks.post_finish(upload) == {}
    youtube_lesson.refresh_from_db()
    assert youtube_lesson.original_path and youtube_lesson.provider == Provider.YOUTUBE
    assert playable()["provider"] == "youtube"
