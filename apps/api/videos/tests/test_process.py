"""The processing pipeline on real generated clips (US1-4…6, FR-007..FR-009, research R4)."""

import shutil
from pathlib import Path
from unittest import mock

import pytest

from videos import pipeline
from videos.models import Status, VideoAsset

pytestmark = pytest.mark.django_db


def uploaded(volumes, clip: Path, **kwargs) -> VideoAsset:
    video = VideoAsset.objects.create(title=clip.stem, **kwargs)
    target = volumes["originals"] / str(video.pk) / clip.name
    target.parent.mkdir(parents=True)
    shutil.copy(clip, target)
    video.original_path = f"{video.pk}/{clip.name}"
    video.save()
    return video


def stream_dir(volumes, video) -> Path:
    return volumes["media"] / video.stream_path


@pytest.fixture(autouse=True)
def no_revalidation():
    with mock.patch("videos.pipeline.revalidate.schedule") as schedule:
        yield schedule


def test_1080p_source_gets_four_qualities_poster_and_thumbnails(volumes, clips, no_revalidation):
    video = uploaded(volumes, clips["1080p"])
    pipeline.run(video.pk)
    video.refresh_from_db()
    assert video.status == Status.READY, video.error
    assert [r["height"] for r in video.renditions] == [360, 480, 720, 1080]
    assert (video.width, video.height, video.has_audio) == (1920, 1080, True)
    assert video.duration_seconds == pytest.approx(6, abs=0.2)
    assert len(video.checksum_sha256) == 64 and video.progress == 100
    out = stream_dir(volumes, video)
    master = (out / "master.m3u8").read_text()
    assert master.count("#EXT-X-STREAM-INF") == 4 and "1080/index.m3u8" in master
    assert list((out / "1080").glob("init*.mp4")) and list((out / "720").glob("seg_*.m4s"))
    assert not list(out.glob("init*.mp4")) and not list(Path.cwd().glob("init*.mp4"))
    assert (out / "thumbs_001.jpg").exists()
    assert (out / "thumbnails.vtt").read_text().startswith("WEBVTT")
    assert video.poster is not None and video.poster.collection.name == "Video posters"
    assert video.thumbnails_path == f"{video.stream_path}/thumbnails.vtt"
    no_revalidation.assert_called_once()


def test_720p_source_is_never_upscaled(volumes, clips):
    video = uploaded(volumes, clips["720p"])
    pipeline.run(video.pk)
    video.refresh_from_db()
    assert [r["height"] for r in video.renditions] == [360, 480, 720]


def test_vertical_and_silent_sources(volumes, clips):
    vertical = uploaded(volumes, clips["vertical"])
    silent = uploaded(volumes, clips["silent"])
    pipeline.run(vertical.pk)
    pipeline.run(silent.pk)
    vertical.refresh_from_db()
    silent.refresh_from_db()
    assert (vertical.width, vertical.height) == (720, 1280)
    assert [r["height"] for r in vertical.renditions] == [360, 480, 720]
    assert silent.status == Status.READY and silent.has_audio is False


@pytest.mark.parametrize("clip", ["corrupt", "text"])
def test_broken_files_fail_with_a_reason_and_keep_the_original(volumes, clips, clip):
    video = uploaded(volumes, clips[clip])
    pipeline.run(video.pk)
    video.refresh_from_db()
    assert video.status == Status.FAILED and video.error
    assert (volumes["originals"] / video.original_path).exists()
    assert not list((volumes["media"]).glob("videos/*"))  # no partial output left behind


def test_missing_original_fails(volumes):
    video = VideoAsset.objects.create(title="gone", original_path="1/none.mp4")
    pipeline.run(video.pk)
    video.refresh_from_db()
    assert video.status == Status.FAILED and "missing" in video.error


def test_reprocessing_switches_streams_and_removes_the_old_one(volumes, clips):
    video = uploaded(volumes, clips["silent"])
    pipeline.run(video.pk)
    video.refresh_from_db()
    old = video.stream_path
    video.retry()
    pipeline.run(video.pk)
    video.refresh_from_db()
    assert video.status == Status.READY and video.stream_path != old
    assert not (volumes["media"] / old).exists()


def test_custom_poster_is_kept(volumes, clips):
    video = uploaded(volumes, clips["silent"], poster_is_custom=True)
    pipeline.run(video.pk)
    video.refresh_from_db()
    assert video.poster is None and video.poster_is_custom  # processing never overwrites it


def test_ready_or_failed_assets_are_not_picked_up_twice(volumes):
    video = VideoAsset.objects.create(title="x", status=Status.FAILED)
    pipeline.run(video.pk)
    video.refresh_from_db()
    assert video.status == Status.FAILED and video.attempts == 0
