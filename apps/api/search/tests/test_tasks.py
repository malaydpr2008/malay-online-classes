"""US6 (FR-027, research R8): background work and the beat schedule."""

import pytest
from django.conf import settings

from search import indexing, tasks
from search.models import SearchDocument, SearchEmbedding
from search.tests.factories import library

pytestmark = pytest.mark.django_db


def test_beat_runs_the_sweep_and_the_prune():
    schedule = {entry["task"] for entry in settings.CELERY_BEAT_SCHEDULE.values()}
    assert {"search.embed_pending", "search.prune"} <= schedule


def test_sweep_catches_up_on_embeddings_missed_while_the_worker_was_down(monkeypatch):
    monkeypatch.setattr(indexing, "on_pending", None)  # the worker was down: nothing was queued
    library()
    SearchEmbedding.objects.all().delete()
    assert (
        sum(row["pending"] for row in indexing.status().values()) == SearchDocument.objects.count()
    )
    written = tasks.embed_pending()
    assert written == SearchDocument.objects.count()
    assert sum(row["pending"] for row in indexing.status().values()) == 0


def test_reindex_task_rebuilds_given_items():
    lib = library()
    key = lib["loops"].translation_key
    SearchDocument.objects.filter(key=key).delete()
    tasks.reindex("lesson", [str(key)])
    assert SearchDocument.objects.filter(key=key).exists()


def test_unavailable_youtube_video_hides_its_lesson():
    from courses.tests.factories import video_lesson

    lib = library()
    chapter = lib["loops"].get_parent()
    from videos.models import VideoAsset

    video = VideoAsset.objects.create(
        title="Clip",
        provider="youtube",
        youtube_id="abcdefghijk",
        status="ready",
        youtube_available=True,
        duration_seconds=300,
    )
    clip = video_lesson(chapter, video, slug="loops-clip", title="Loops on video")
    assert SearchDocument.objects.filter(key=clip.translation_key).exists()
    video.youtube_available = False
    video.save()  # the sync marks it unavailable: the lesson is hidden, not unpublished
    assert not SearchDocument.objects.filter(key=clip.translation_key).exists()
