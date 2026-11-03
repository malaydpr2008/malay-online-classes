"""Embed page data and block 14 / trailer (004 US5, FR-025, FR-026, research R7, R14)."""

import pytest
from django.test import Client

from cms.blocks.video import VideoBlock
from cms.tests.factories import build_site
from courses.models import ChapterPage
from courses.tests.factories import course, ready_video, site, video_lesson
from videos.models import Status, VideoAsset

pytestmark = pytest.mark.django_db


def embed(token):
    return Client().get(f"/api/v1/videos/embed/{token}/")


def test_unreferenced_or_unplayable_videos_are_not_embeddable():
    video = ready_video()
    assert embed(video.embed_token).status_code == 404  # not used by published content
    assert embed("no-such-token").status_code == 404


def test_video_of_a_live_lesson_is_embeddable_and_draft_lessons_are_not():
    site()
    chapter = ChapterPage.objects.child_of(course(chapters=1, lessons=1)).first()
    video = ready_video(title="Shapes")
    lesson = video_lesson(chapter, video)
    response = embed(video.embed_token)
    assert response.status_code == 200 and response.json()["hls_url"].endswith("master.m3u8")
    assert response.json()["markers"] == []
    lesson.unpublish()
    assert embed(video.embed_token).status_code == 404


def test_trailer_of_a_live_course():
    site()
    page = course(chapters=1, lessons=1)
    video = ready_video(title="Trailer")
    page.trailer = video
    page.save_revision().publish()
    assert embed(video.embed_token).status_code == 200
    body = Client().get(f"/api/v1/courses/{page.slug}/").json()
    assert body["trailer"]["embed_url"] == f"/embed/video/{video.embed_token}"
    assert body["trailer"]["title"] == page.title
    page.trailer = None
    page.save_revision().publish()
    assert Client().get(f"/api/v1/courses/{page.slug}/").json()["trailer"] is None


def block_value(**raw):
    block = VideoBlock()
    return block, block.to_python({"provider": "library", "title": "Watch", **raw})


def test_library_block_representation():
    video = ready_video(width=1280, height=720, duration=95)
    block, value = block_value(video=video.pk)
    data = block.get_api_representation(value)
    assert data["video"] == video.embed_token and data["video_id"] == ""
    assert data["embed_url"] == f"/embed/video/{video.embed_token}"
    assert data["duration_seconds"] == 95 and data["aspect_ratio"] == pytest.approx(1.7778)


def test_library_block_with_unready_video_renders_nothing():
    video = VideoAsset.objects.create(title="busy", status=Status.PROCESSING)
    block, value = block_value(video=video.pk)
    data = block.get_api_representation(value)
    assert data["embed_url"] is None and data["video"] is None


def test_existing_youtube_blocks_are_unchanged():
    block, value = block_value(provider="youtube", url="https://youtu.be/dQw4w9WgXcQ")
    data = block.get_api_representation(value)
    assert data["video_id"] == "dQw4w9WgXcQ" and data["embed_url"] is None


@pytest.mark.parametrize(
    ("raw", "field"),
    [({"provider": "library"}, "video"), ({"provider": "youtube", "url": ""}, "url")],
)
def test_block_needs_the_matching_source(raw, field):
    from wagtail.blocks.struct_block import StructBlockValidationError

    block, value = block_value(**raw)
    with pytest.raises(StructBlockValidationError) as error:
        block.clean(value)
    assert field in error.value.block_errors


def test_block_on_a_live_page_makes_the_video_embeddable():
    about = build_site()["about"]
    video = ready_video(title="On a page")
    about.body = [{"type": "video", "value": {"provider": "library", "video": video.pk,
                                             "title": "Watch"}}]  # fmt: skip
    about.save_revision().publish()
    assert embed(video.embed_token).status_code == 200
