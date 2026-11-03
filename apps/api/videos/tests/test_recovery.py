"""Crash recovery (research R4) and unfinished-upload purge (FR-006)."""

import json
import os
import time
from datetime import timedelta
from unittest import mock

import pytest
from django.utils import timezone

from videos.models import Status, VideoAsset
from videos.tasks import purge_stale_uploads, recover_stale

pytestmark = pytest.mark.django_db


def processing(attempts, minutes_ago):
    video = VideoAsset.objects.create(title="x", status=Status.PROCESSING, attempts=attempts)
    VideoAsset.objects.filter(pk=video.pk).update(
        heartbeat_at=timezone.now() - timedelta(minutes=minutes_ago)
    )
    return video


def test_stale_processing_is_requeued_until_the_last_attempt():
    stale, fresh, exhausted = processing(1, 30), processing(1, 1), processing(3, 30)
    with mock.patch("videos.tasks.process.delay") as delay:
        assert recover_stale() == 1
    delay.assert_called_once_with(stale.pk)
    exhausted.refresh_from_db()
    fresh.refresh_from_db()
    assert exhausted.status == Status.FAILED and "interrupted" in exhausted.error
    assert fresh.status == Status.PROCESSING


def age(path, hours):
    old = time.time() - hours * 3600
    os.utime(path, (old, old))


def test_purge_removes_only_old_unfinished_uploads(volumes):
    root = volumes["uploads"]

    def upload(name, *, size, written, hours):
        (root / name).write_bytes(b"x" * written)
        (root / f"{name}.info").write_text(json.dumps({"ID": name, "Size": size}))
        age(root / name, hours)
        age(root / f"{name}.info", hours)

    upload("old", size=100, written=10, hours=30)
    upload("young", size=100, written=10, hours=2)
    upload("finished", size=10, written=10, hours=30)
    assert purge_stale_uploads() == 1
    assert sorted(p.name for p in root.iterdir()) == [
        "finished", "finished.info", "young", "young.info",
    ]  # fmt: skip
