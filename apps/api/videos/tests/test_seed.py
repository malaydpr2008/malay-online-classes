"""seed_videos (004 FR-031): idempotent demo videos and a bilingual video course."""

import pytest
from django.core.management import call_command
from django.test import Client

from courses.models import LessonCaption, LessonPage
from videos.models import Status, VideoAsset

pytestmark = pytest.mark.django_db


def test_seed_videos_twice(volumes, clips, settings):
    settings.CMS_REVALIDATE_SECRET = ""
    call_command("seed_cms", verbosity=0)
    call_command("seed_courses", verbosity=0)
    for _ in range(2):
        call_command("seed_videos", verbosity=0)
    assert VideoAsset.objects.count() == 2
    assert Client().get("/api/v1/masterclasses/thinking-with-shapes/").status_code == 200
    assert VideoAsset.objects.filter(status=Status.READY).count() == 2
    assert LessonPage.objects.filter(kind="video").count() == 6  # 3 lessons, en + hi
    assert LessonCaption.objects.count() == 8  # en + hi tracks, synced onto the Hindi lesson too
    body = Client().get("/api/v1/courses/shapes-on-video/lessons/shapes-video/",
                        {"locale": "hi"}).json()  # fmt: skip
    video = body["lesson"]["video"]
    assert video["provider"] == "self" and video["hls_url"].endswith("/master.m3u8")
    assert [m["label"] for m in video["markers"]] == ["परिचय", "वर्ग", "सारांश"]
    assert video["transcript"]["language"] == "hi" and video["transcript"]["kind"] == "timed"
