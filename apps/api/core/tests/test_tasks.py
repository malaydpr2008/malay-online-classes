from datetime import datetime
from unittest.mock import patch

from django.conf import settings
from django.core.cache import cache

from core import tasks


def test_heartbeat_writes_timestamp_with_300s_ttl():
    with patch.object(tasks, "cache") as fake_cache:
        tasks.heartbeat()
    key, value = fake_cache.set.call_args.args[:2]
    assert key == "worker:last_heartbeat"
    assert fake_cache.set.call_args.kwargs["timeout"] == 300
    datetime.fromisoformat(value)


def test_heartbeat_value_is_readable_from_cache():
    tasks.heartbeat.delay()  # eager in tests
    assert cache.get("worker:last_heartbeat")


def test_heartbeat_is_scheduled_every_60_seconds():
    entry = settings.CELERY_BEAT_SCHEDULE["core-heartbeat"]
    assert entry["task"] == "core.heartbeat"
    assert entry["schedule"] == 60.0
