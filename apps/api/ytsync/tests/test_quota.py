"""US4: the daily sync stays far inside the free quota and stops cleanly (SC-003, FR-017-FR-019)."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from django.core.cache import cache
from django.utils import timezone

from courses.models import LessonPage
from ytsync import sync, tasks
from ytsync.client import YouTubeClient, YouTubeError
from ytsync.models import Outcome, ProblemKind, SyncedItem, SyncProblem, SyncRun, Trigger

from .factories import Generated, make_link, run

pytestmark = pytest.mark.django_db


def test_200_video_playlist_costs_9_units(series, chapter, big_playlist):
    link = make_link(chapter=chapter, playlist_id=big_playlist.playlist)
    result = run(link, client=big_playlist.client())
    assert result.units == 9 and result.summary["new"] == 200


def test_600_video_playlist_pages_fully(series, chapter):
    big = Generated("PLgenerated06", count=600, prefix="s")
    client = big.client()
    fetched = sync.fetch(client, make_link(chapter=chapter, playlist_id=big.playlist))
    assert len(fetched.order) == 600 and client.units == 1 + 12 + 12


def test_daily_volume_10_playlists_of_200(series, chapter):
    """SC-003: a day of syncs (10 playlists x 200 videos) stays at or under 100 units.

    A run's YouTube cost doesn't depend on what the site holds (R3): 1 playlist call, 1 per page
    of 50 entries, 1 per 50 videos. So the reads alone are measured here; the apply step is
    covered with 200 videos in test_200_video_playlist_costs_9_units.
    """
    total = 0
    for n in range(10):
        big = Generated(f"PLvolume{n:04d}", count=200, prefix=f"v{n}")
        client = big.client()
        sync.fetch(client, make_link(chapter=chapter, playlist_id=big.playlist))
        total += client.units
    print(f"Daily sync of 10 x 200 videos: {total} units")
    assert total == 90 and total <= 100


def test_units_today_resets_at_pacific_midnight(series, chapter):
    link = make_link(chapter=chapter)
    pacific = ZoneInfo("America/Los_Angeles")
    yesterday = datetime.now(pacific) - timedelta(days=1)
    old = SyncRun.objects.create(link=link, trigger=Trigger.DAILY, units=500)
    SyncRun.objects.filter(pk=old.pk).update(started_at=yesterday)
    SyncRun.objects.create(link=link, trigger=Trigger.DAILY, units=7)
    assert sync.units_today() == 7


def test_ceiling_stops_runs_and_opens_one_problem(series, chapter, settings):
    settings.YOUTUBE_DAILY_UNIT_CEILING = 5
    link = make_link(chapter=chapter)
    SyncRun.objects.create(link=link, trigger=Trigger.DAILY, units=5)
    first = run(link)
    second = run(link)
    assert first.outcome == second.outcome == Outcome.SKIPPED and first.units == 0
    assert (
        SyncProblem.objects.filter(kind=ProblemKind.CEILING_REACHED, cleared_at=None).count() == 1
    )
    assert not LessonPage.objects.descendant_of(chapter).exists()


def test_quota_exceeded_from_youtube(series, chapter):
    link = make_link(chapter=chapter)
    result = run(link, "quota")
    assert result.outcome == Outcome.ERROR
    assert SyncProblem.objects.filter(kind=ProblemKind.CEILING_REACHED).exists()


def test_rejected_key_changes_nothing(series, chapter):
    link = make_link(chapter=chapter)
    run(link)
    before = list(LessonPage.objects.descendant_of(chapter).values_list("pk", "title"))
    result = run(link, "key_invalid")
    assert result.outcome == Outcome.ERROR and "rejected" in result.error
    assert list(LessonPage.objects.descendant_of(chapter).values_list("pk", "title")) == before
    link.refresh_from_db()
    assert link.last_outcome == Outcome.ERROR


class Down:
    def get(self, method, params):
        raise YouTubeError("outage", "YouTube is not answering")


def test_outage_alerts_only_after_three_runs(series, chapter):
    link = make_link(chapter=chapter)
    for expected in (0, 0, 1):
        run(link, client=YouTubeClient(Down()))
        assert SyncProblem.objects.filter(kind=ProblemKind.YOUTUBE_OUTAGE).count() == expected
    run(link)
    assert not SyncProblem.objects.filter(kind=ProblemKind.YOUTUBE_OUTAGE, cleared_at=None).exists()


def test_concurrent_run_is_skipped(series, chapter):
    link = make_link(chapter=chapter)
    cache.add(f"ytsync:lock:{link.pk}", 1, 60)
    result = run(link)
    assert result.outcome == Outcome.SKIPPED and result.units == 0
    cache.delete(f"ytsync:lock:{link.pk}")
    assert run(link).outcome == Outcome.OK


def test_failure_mid_apply_rolls_the_playlist_back(series, chapter, monkeypatch):
    link = make_link(chapter=chapter)

    def boom(*args, **kwargs):
        raise RuntimeError("disk full")

    monkeypatch.setattr(sync, "_reorder", boom)
    result = run(link)
    assert result.outcome == Outcome.ERROR and "disk full" in result.error
    assert not LessonPage.objects.descendant_of(chapter).exists()
    assert not SyncedItem.objects.exists()


def test_sync_all_runs_every_link_and_prunes(series, chapter, settings):
    link = make_link(chapter=chapter)
    old = SyncRun.objects.create(link=link, trigger=Trigger.DAILY)
    SyncRun.objects.filter(pk=old.pk).update(started_at=timezone.now() - timedelta(days=91))
    assert tasks.sync_all() == 1  # eager in tests
    assert not SyncRun.objects.filter(pk=old.pk).exists()
    assert LessonPage.objects.descendant_of(chapter).count() == 3


def test_sync_all_without_key_does_nothing(series, chapter, settings):
    settings.YOUTUBE_FIXTURES = False
    settings.YOUTUBE_API_KEY = ""
    make_link(chapter=chapter)
    assert tasks.sync_all() == 0
