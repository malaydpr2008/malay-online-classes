"""VideoAsset: fields, constraints and the self-hosted pipeline state machine (data-model.md)."""

import pytest
from django.db import IntegrityError, transaction

from videos.models import InvalidTransition, Provider, Status, VideoAsset

pytestmark = pytest.mark.django_db


def asset(**kwargs):
    return VideoAsset.objects.create(title="Lecture", **kwargs)


def test_new_upload_starts_uploaded_with_unguessable_embed_token():
    first, second = asset(), asset()
    assert first.status == Status.UPLOADED and first.provider == Provider.SELF
    assert len(first.embed_token) >= 16 and first.embed_token != second.embed_token
    assert str(first.pk) not in first.embed_token


def test_youtube_asset_needs_id_and_duration():
    with pytest.raises(IntegrityError), transaction.atomic():
        asset(provider=Provider.YOUTUBE, status=Status.READY, duration_seconds=60)
    with pytest.raises(IntegrityError), transaction.atomic():
        asset(provider=Provider.YOUTUBE, youtube_id="dQw4w9WgXcQ", status=Status.READY)
    ok = asset(provider=Provider.YOUTUBE, youtube_id="dQw4w9WgXcQ", status=Status.READY,
               duration_seconds=212)  # fmt: skip
    assert ok.available_providers == {Provider.YOUTUBE} and ok.is_playable


def test_progress_is_bounded():
    with pytest.raises(IntegrityError), transaction.atomic():
        asset(progress=101)


def test_happy_path_to_ready():
    video = asset()
    video.start_processing()
    assert video.status == Status.PROCESSING and video.attempts == 1 and video.heartbeat_at
    video.mark_ready(stream_path="videos/abc", renditions=[{"height": 720, "bitrate": 2800000}])
    video.refresh_from_db()
    assert video.status == Status.READY and video.progress == 100 and video.ready_at
    assert video.available_providers == {Provider.SELF} and video.is_playable


def test_failure_and_retry():
    video = asset()
    video.start_processing()
    video.mark_failed("Not a video file.")
    assert video.status == Status.FAILED and video.error == "Not a video file."
    assert not video.is_playable
    video.retry()
    assert video.status == Status.UPLOADED and video.error == "" and video.attempts == 0


def test_reprocessing_a_ready_video_keeps_it_playable():
    video = asset()
    video.start_processing()
    video.mark_ready(stream_path="videos/old", renditions=[])
    video.start_processing()
    assert video.status == Status.PROCESSING
    assert video.is_playable  # the old stream keeps playing until the new one is ready


@pytest.mark.parametrize("action", ["mark_ready", "mark_failed"])
def test_illegal_transitions_are_refused(action):
    video = asset()
    with pytest.raises(InvalidTransition):
        if action == "mark_ready":
            video.mark_ready(stream_path="videos/x", renditions=[])
        else:
            video.mark_failed("boom")


def test_retry_only_from_failed_or_ready():
    with pytest.raises(InvalidTransition):
        asset().retry()


def test_aspect_ratio():
    assert asset(width=1920, height=1080).aspect_ratio == pytest.approx(16 / 9, rel=1e-3)
    assert asset().aspect_ratio == pytest.approx(16 / 9, rel=1e-3)  # unknown → 16:9 box
