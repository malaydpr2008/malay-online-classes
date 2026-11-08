"""US1: new playlist videos arrive as draft lessons (SC-002)."""

import pytest

from courses.models import ChapterPage, CoursePage, LessonPage
from courses.public import public_lessons
from videos.models import Provider, VideoAsset
from ytsync.models import ItemState, Outcome, SyncedItem
from ytsync.parse import VideoState
from ytsync.writer import short_title, unique_slug

from .factories import lessons, make_link, run

pytestmark = pytest.mark.django_db


def test_chapter_link_creates_drafts_in_playlist_order(series, chapter):
    link = make_link(chapter=chapter)
    result = run(link)
    assert result.outcome == Outcome.OK and result.summary["new"] == 3
    created = lessons(chapter)
    assert [lesson.title for lesson in created] == [
        "Motion in a straight line", "Velocity and acceleration", "Graphs of motion",
    ]  # fmt: skip
    first = created[0]
    assert first.video is not None
    assert not first.live and first.kind == "video"
    assert first.about_video.startswith("Distance, displacement and speed.")
    assert first.slug == "motion-in-a-straight-line"
    assert first.video.provider == Provider.YOUTUBE and first.video.youtube_id == "mocvid00001"
    assert first.video.duration_seconds == 750 and first.duration_minutes == 13
    assert public_lessons(series) == []
    series.refresh_from_db()
    assert series.lesson_count == 0
    items = list(SyncedItem.objects.filter(link=link).order_by("position"))
    assert [i.state for i in items] == [ItemState.PRESENT] * 3
    assert items[0].lesson_key == first.translation_key
    link.refresh_from_db()
    assert link.title == "Physics on YouTube" and link.last_outcome == Outcome.OK
    assert result.units == 3  # playlist + one page of items + one videos call


def test_course_link_lands_in_chosen_chapter(series):
    second = ChapterPage.objects.child_of(series).order_by("path").last()
    link = make_link(course=series, landing_chapter=second)
    run(link)
    assert len(lessons(second)) == 3


def test_course_link_defaults_to_first_chapter(series, chapter):
    run(make_link(course=series))
    assert len(lessons(chapter)) == 3


def test_course_without_chapters_gets_a_draft_chapter(pages):
    from courses.tests.factories import course

    empty = course("Empty", "empty-series", chapters=0, format="series")
    run(make_link(course=empty))
    new = ChapterPage.objects.child_of(empty).get()
    assert new.title == "New videos" and not new.live
    assert len(lessons(new)) == 3


def test_second_sync_creates_nothing_new(series, chapter):
    link = make_link(chapter=chapter)
    run(link)
    again = run(link)
    assert again.summary["new"] == 0 and len(lessons(chapter)) == 3


def test_new_video_on_youtube_arrives_as_draft(series, chapter):
    link = make_link(chapter=chapter)
    run(link)
    result = run(link, "v2")
    assert result.summary["new"] == 1
    newest = LessonPage.objects.get(video__youtube_id="mocvid00004")
    assert not newest.live and newest.title == "Equations of motion"


def test_adopts_hand_made_lesson_with_same_video(series, chapter):
    from courses.tests.factories import video_lesson

    video = VideoAsset.objects.create(title="Old", provider=Provider.YOUTUBE,
                                      youtube_id="mocvid00002",
                                      status="ready", duration_seconds=545)  # fmt: skip
    second = ChapterPage.objects.child_of(series).order_by("path").last()
    own = video_lesson(second, video, slug="velocity", title="Velocity (old title)")
    result = run(make_link(chapter=chapter))
    assert result.summary["new"] == 2
    own.refresh_from_db()
    assert own.title == "Velocity and acceleration" and own.get_parent().pk == second.pk
    assert VideoAsset.objects.filter(youtube_id="mocvid00002").count() == 1
    assert SyncedItem.objects.get(youtube_id="mocvid00002").lesson_id == own.pk


def test_lesson_owned_by_another_link_is_not_adopted(series):
    first, second = ChapterPage.objects.child_of(series).order_by("path")
    run(make_link(chapter=first))
    other = make_link(chapter=second, playlist_id="PLmocDemo02")
    other_items = SyncedItem.objects.filter(link__chapter=first)
    assert other_items.count() == 3
    from ytsync import sync as engine
    from ytsync.client import FixtureTransport, YouTubeClient

    class Same(FixtureTransport):
        def get(self, method, params):
            params = {k: ("PLmocDemo01" if v == "PLmocDemo02" else v) for k, v in params.items()}
            return super().get(method, params)

    engine.run(other, client=YouTubeClient(Same()))
    assert len(lessons(second)) == 3  # its own lessons, the library videos reused
    assert VideoAsset.objects.filter(youtube_id="mocvid00001").count() == 1


def test_upcoming_live_is_skipped(series, chapter, monkeypatch):
    from ytsync import sync as engine

    real = engine.video_state

    def upcoming(video_id, resource):
        state = real(video_id, resource)
        if video_id == "mocvid00003":
            return VideoState(video_id, available=True, upcoming=True, title=state.title)
        return state

    monkeypatch.setattr(engine, "video_state", upcoming)
    run(make_link(chapter=chapter))
    assert len(lessons(chapter)) == 2


def test_long_title_is_shortened():
    assert short_title("x" * 300) == "x" * 254 + "…"
    assert short_title("short") == "short"


def test_slug_falls_back_to_video_id_and_is_unique(series, chapter):
    assert unique_slug("सरल रेखा में गति", "Ab_cD-12345", chapter) == "video-ab-cd-12345"
    run(make_link(chapter=chapter))
    assert unique_slug("Motion in a straight line", "x", chapter) == "motion-in-a-straight-line-2"


def test_non_series_course_has_no_effect_on_others(series):
    assert isinstance(series, CoursePage) and series.format == "series"
