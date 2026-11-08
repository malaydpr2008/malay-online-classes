"""US2: chapter order follows the playlist (FR-010, R7); a no-op sync writes nothing (SC-005)."""

import time

import pytest
from wagtail.models import PageLogEntry, Revision

from courses.models import ChapterPage, LessonPage
from courses.tests.factories import rich_text
from ytsync import writer

from .factories import lessons, make_link, run

pytestmark = pytest.mark.django_db


def titles(chapter):
    return [lesson.title for lesson in lessons(chapter)]


def test_reorder_follows_playlist(series, chapter):
    link = make_link(chapter=chapter)
    run(link)
    result = run(link, "v2")  # order 1, 3, 2 + new 4
    assert titles(chapter) == [
        "Motion in a straight line (updated)", "Graphs of motion",
        "Velocity and acceleration", "Equations of motion",
    ]  # fmt: skip
    assert result.summary["moved"] >= 1


def test_non_synced_lessons_keep_their_slots(series, chapter):
    link = make_link(chapter=chapter)
    run(link)
    note = LessonPage(title="Formula sheet", slug="formula-sheet",
                      body=[rich_text("<p>v = u + at</p>")])  # fmt: skip
    first = lessons(chapter)[0]
    first.add_sibling(pos="right", instance=note)
    note.save_revision()
    run(link, "v2")
    order = titles(chapter)
    assert order.index("Formula sheet") == 1  # its slot is unchanged
    assert order[0].startswith("Motion") and order[2] == "Graphs of motion"


def test_moved_to_another_chapter_stays(series, chapter):
    link = make_link(chapter=chapter)
    run(link)
    second = ChapterPage.objects.child_of(series).order_by("path").last()
    lesson = LessonPage.objects.get(video__youtube_id="mocvid00002")
    lesson.move(second, "last-child")
    run(link, "v2")
    assert LessonPage.objects.get(pk=lesson.pk).get_parent().pk == second.pk


def test_unchanged_order_makes_no_moves(series, chapter):
    link = make_link(chapter=chapter)
    run(link)
    ids = [lesson.pk for lesson in lessons(chapter)]
    assert writer.reorder(chapter, ids) == 0


def test_identical_second_run_writes_nothing(series, chapter, monkeypatch):
    link = make_link(chapter=chapter)
    run(link)
    revisions = Revision.objects.count()
    entries = PageLogEntry.objects.count()
    calls = []
    monkeypatch.setattr("ytsync.sync.revalidate.schedule", lambda: calls.append(1))
    monkeypatch.setattr("cms.revalidate.schedule", lambda: calls.append(1))
    result = run(link)
    assert result.summary == {"new": 0, "updated": 0, "unavailable": 0, "left": 0, "moved": 0,
                              "hindi": 0}  # fmt: skip
    assert Revision.objects.count() == revisions
    assert PageLogEntry.objects.count() == entries
    assert calls == []


def test_unchanged_sync_of_200_videos_is_fast(series, chapter, big_playlist):
    link = make_link(chapter=chapter, playlist_id=big_playlist.playlist)
    run(link, client=big_playlist.client())
    revisions = Revision.objects.count()
    started = time.perf_counter()
    result = run(link, client=big_playlist.client())
    elapsed = time.perf_counter() - started
    assert result.summary["updated"] == 0 and Revision.objects.count() == revisions
    assert result.units == 9  # 1 playlist + 4 item pages + 4 video batches
    print(f"\n200 unchanged videos: {elapsed:.2f} s, {result.units} units")
    assert elapsed < 30
