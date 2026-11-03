"""Playable shape per provider; never an original path (contracts/videos-api.md, SC-008)."""

import json

import pytest

from videos.models import Provider, Status, VideoAsset
from videos.playable import playable as build
from videos.serializers import PlayableSerializer

pytestmark = pytest.mark.django_db


def playable(*args, **kwargs) -> dict:
    data = build(*args, **kwargs)
    assert data is not None
    return data


def ready_self(**kwargs):
    video = VideoAsset.objects.create(
        title="Lecture", width=1280, height=720, duration_seconds=95.5,
        original_path="7/secret-original.mp4", **kwargs,
    )  # fmt: skip
    video.start_processing()
    video.mark_ready(stream_path="videos/tok123", renditions=[{"height": 720, "bitrate": 1}])
    video.thumbnails_path = "videos/tok123/thumbnails.vtt"
    return video


def test_self_hosted_playable():
    data = playable(ready_self(), title="Quadratics",
                    markers=[{"time": 0, "label": "Intro"}])  # fmt: skip
    assert data["provider"] == "self"
    assert data["hls_url"] == "/media/videos/tok123/master.m3u8"
    assert data["thumbnails_url"] == "/media/videos/tok123/thumbnails.vtt"
    assert data["youtube_id"] is None and data["aspect_ratio"] == pytest.approx(1.7778)
    assert data["markers"] == [{"time": 0, "label": "Intro"}]
    serializer = PlayableSerializer(data=data)
    assert serializer.is_valid(), serializer.errors


def test_youtube_playable_has_no_stream_urls():
    video = VideoAsset.objects.create(
        title="YT", provider=Provider.YOUTUBE, youtube_id="dQw4w9WgXcQ",
        status=Status.READY, duration_seconds=212,
    )  # fmt: skip
    data = playable(video, title="YT")
    assert data["provider"] == "youtube" and data["youtube_id"] == "dQw4w9WgXcQ"
    assert data["hls_url"] is None and data["thumbnails_url"] is None


def test_unplayable_assets_give_none():
    assert build(None, title="x") is None
    assert build(VideoAsset.objects.create(title="new"), title="x") is None


def test_original_never_exposed():
    assert "secret-original" not in json.dumps(playable(ready_self(), title="x"))
