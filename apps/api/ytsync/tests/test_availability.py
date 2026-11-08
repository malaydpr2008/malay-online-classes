"""US3: videos that disappear from YouTube or the playlist are hidden safely (FR-011, FR-012)."""

import pytest

from cms.site_setup import ensure_translation
from courses.models import LessonPage
from courses.public import public_lessons
from videos.models import VideoAsset
from ytsync import services
from ytsync.models import ItemState, ProblemKind, SyncedItem, SyncProblem
from ytsync.parse import VideoState

from .factories import make_link, publish, run

pytestmark = pytest.mark.django_db


@pytest.fixture
def published(series, chapter):
    """All three synced lessons published."""
    link = make_link(chapter=chapter)
    run(link)
    for lesson in LessonPage.objects.descendant_of(chapter):
        publish(lesson)
    series.refresh_from_db()
    assert series.lesson_count == 3
    return link


def titles(course):
    return [lesson.title for lesson in public_lessons(course)]


def test_private_video_is_hidden_and_comes_back(published, series):
    run(published, "v3")
    video = VideoAsset.objects.get(youtube_id="mocvid00002")
    assert not video.youtube_available and not video.is_playable
    assert "Velocity and acceleration" not in titles(series)
    series.refresh_from_db()
    assert series.lesson_count == 2
    problem = SyncProblem.objects.get(kind=ProblemKind.UNAVAILABLE)
    assert problem.detail == "missing" and problem.cleared_at is None

    run(published)  # back on YouTube
    video.refresh_from_db()
    assert video.youtube_available and "Velocity and acceleration" in titles(series)
    series.refresh_from_db()
    assert series.lesson_count == 3
    problem.refresh_from_db()
    assert problem.cleared_at is not None


@pytest.mark.parametrize("reason", ["private", "processing", "not_embeddable", "blocked"])
def test_every_unavailable_reason_hides(published, series, monkeypatch, reason):
    from ytsync import sync as engine

    real = engine.video_state

    def broken(video_id, resource):
        state = real(video_id, resource)
        if video_id == "mocvid00003":
            return VideoState(video_id, available=False, reason=reason, title=state.title)
        return state

    monkeypatch.setattr(engine, "video_state", broken)
    run(published)
    assert "Graphs of motion" not in titles(series)
    assert SyncProblem.objects.get(kind=ProblemKind.UNAVAILABLE).detail == reason


def test_unavailable_video_is_hidden_everywhere_it_plays(published):
    run(published, "v3")
    from videos.playable import playable

    assert playable(VideoAsset.objects.get(youtube_id="mocvid00002"), title="x") is None


def test_left_playlist_hides_only_that_lesson(published, series, chapter):
    ensure_translation(series, "hi", title="YouTube पर भौतिकी")
    ensure_translation(chapter, "hi", title="अध्याय 1")
    lesson = LessonPage.objects.get(video__youtube_id="mocvid00003")
    ensure_translation(lesson, "hi", title="गति के ग्राफ़")
    result = run(published, "v4")
    assert result.summary["left"] == 1
    item = SyncedItem.objects.get(youtube_id="mocvid00003")
    assert item.state == ItemState.LEFT
    assert "Graphs of motion" not in titles(series)
    assert VideoAsset.objects.get(youtube_id="mocvid00003").is_playable  # still plays elsewhere
    lesson.refresh_from_db()
    assert lesson.live  # hidden, not unpublished
    series.refresh_from_db()
    assert series.lesson_count == 2
    assert SyncProblem.objects.filter(kind=ProblemKind.LEFT_PLAYLIST, cleared_at=None).count() == 1


def test_back_in_playlist_returns_by_itself(published, series):
    run(published, "v4")
    run(published)
    assert SyncedItem.objects.get(youtube_id="mocvid00003").state == ItemState.PRESENT
    assert "Graphs of motion" in titles(series)
    assert not SyncProblem.objects.filter(kind=ProblemKind.LEFT_PLAYLIST, cleared_at=None).exists()


def test_keep_on_the_website_detaches(published, series, editor):
    run(published, "v4")
    item = SyncedItem.objects.get(youtube_id="mocvid00003")
    services.keep(item, user=editor)
    item.refresh_from_db()
    assert item.state == ItemState.KEPT
    assert "Graphs of motion" in titles(series)
    series.refresh_from_db()
    assert series.lesson_count == 3
    run(published, "v2")  # the video is back on YouTube and in the playlist: kept stays kept
    item.refresh_from_db()
    assert item.state == ItemState.KEPT
    assert LessonPage.objects.get(pk=item.lesson_id).title == "Graphs of motion"


def test_keep_only_for_left_items(published, editor):
    item = SyncedItem.objects.get(youtube_id="mocvid00001")
    with pytest.raises(services.SyncRuleError):
        services.keep(item, user=editor)


def test_hidden_lesson_is_unchanged_in_admin_titles(published):
    run(published, "v4")
    lesson = LessonPage.objects.get(video__youtube_id="mocvid00003")
    assert services.is_synced(lesson.pk) is not None  # still synced while left
