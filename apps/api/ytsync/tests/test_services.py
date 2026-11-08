"""US6: unlink, delete and bring back; the website can take ownership back (FR-013)."""

import pytest

from courses.models import LessonPage
from courses.public import public_lessons
from ytsync import services
from ytsync.models import ItemState, PlaylistLink, SyncedItem

from .factories import make_link, publish, run

pytestmark = pytest.mark.django_db


@pytest.fixture
def linked(series, chapter):
    link = make_link(chapter=chapter)
    run(link)
    for lesson in LessonPage.objects.descendant_of(chapter):
        publish(lesson)
    return link


def test_unlink_keeps_lessons_public_and_editable(linked, series, editor):
    kept = services.unlink(linked, user=editor)
    assert kept == 3 and not PlaylistLink.objects.exists() and not SyncedItem.objects.exists()
    assert len(public_lessons(series)) == 3
    lesson = LessonPage.objects.get(video__youtube_id="mocvid00001")
    assert services.is_synced(lesson.pk) is None


def test_unlinked_lessons_are_not_touched_later(linked, series, chapter, editor):
    services.unlink(linked, user=editor)
    relinked = make_link(chapter=chapter, playlist_id="PLmocDemo02")
    lesson = LessonPage.objects.get(video__youtube_id="mocvid00001")
    lesson.title = "Edited on the website"
    lesson.save_revision().publish()
    assert relinked.items.count() == 0
    assert LessonPage.objects.get(pk=lesson.pk).title == "Edited on the website"


def test_unlink_shows_hidden_lessons_again(linked, series, editor):
    run(linked, "v4")
    assert len(public_lessons(series)) == 2
    services.unlink(linked, user=editor)
    assert len(public_lessons(series)) == 3
    series.refresh_from_db()
    assert series.lesson_count == 3


def test_deleted_lesson_is_not_recreated(linked, chapter):
    lesson = LessonPage.objects.get(video__youtube_id="mocvid00002")
    lesson.delete()
    item = SyncedItem.objects.get(youtube_id="mocvid00002")
    assert item.state == ItemState.DELETED_ON_SITE and item.lesson_id is None
    run(linked)
    assert not LessonPage.objects.filter(video__youtube_id="mocvid00002").exists()


def test_bring_back_recreates_a_draft(linked, editor):
    LessonPage.objects.get(video__youtube_id="mocvid00002").delete()
    item = SyncedItem.objects.get(youtube_id="mocvid00002")
    services.bring_back(item, user=editor)
    result = run(linked)
    assert result.summary["new"] == 1
    lesson = LessonPage.objects.get(video__youtube_id="mocvid00002")
    assert not lesson.live and lesson.title == "Velocity and acceleration"
    item.refresh_from_db()
    assert item.state == ItemState.PRESENT and item.lesson_id == lesson.pk


def test_bring_back_only_deleted(linked, editor):
    with pytest.raises(services.SyncRuleError):
        services.bring_back(SyncedItem.objects.get(youtube_id="mocvid00001"), user=editor)
