"""US2: a change on YouTube reaches the website (SC-001, FR-006 to FR-009)."""

import pytest
from wagtail.models import PageLogEntry

from cms.site_setup import ensure_translation
from courses.models import LessonPage
from courses.public import public_lessons
from courses.tests.factories import rich_text
from videos.models import VideoAsset
from ytsync.models import SyncedItem

from .factories import make_link, publish, run

pytestmark = pytest.mark.django_db
NEW_TITLE = "Motion in a straight line (updated)"


@pytest.fixture
def synced(series, chapter):
    link = make_link(chapter=chapter)
    run(link)
    lesson = LessonPage.objects.get(video__youtube_id="mocvid00001")
    return link, publish(lesson)


def test_live_lesson_gets_new_title_and_about(synced, series, monkeypatch):
    link, lesson = synced
    calls = []
    monkeypatch.setattr("cms.revalidate.schedule", lambda: calls.append(1))
    run(link, "v2")
    lesson = LessonPage.objects.get(pk=lesson.pk)
    assert lesson.live and lesson.title == NEW_TITLE and not lesson.has_unpublished_changes
    assert lesson.about_video == "Distance, displacement, speed and velocity."
    assert lesson.slug == "motion-in-a-straight-line"  # FR-008
    assert [page.title for page in public_lessons(series)] == [NEW_TITLE]
    entry = PageLogEntry.objects.filter(page=lesson, action="ytsync.update").latest("timestamp")
    assert entry.user is None and entry.data["source"] == "youtube"
    assert VideoAsset.objects.get(youtube_id="mocvid00001").title == NEW_TITLE


def test_editor_draft_is_not_published(synced):
    link, lesson = synced
    lesson.body = [rich_text("<p>Editor's unpublished notes</p>")]
    lesson.save_revision()
    run(link, "v2")
    live = LessonPage.objects.get(pk=lesson.pk)
    assert live.title == NEW_TITLE  # the live page changed
    assert "Editor's unpublished notes" not in str(live.body)  # the draft wasn't published
    draft = live.get_latest_revision_as_object()
    assert draft.title == NEW_TITLE and "Editor's unpublished notes" in str(draft.body)
    assert live.has_unpublished_changes


def test_draft_only_lesson_stays_draft(series, chapter):
    link = make_link(chapter=chapter)
    run(link)
    run(link, "v2")
    lesson = LessonPage.objects.get(video__youtube_id="mocvid00001")
    assert not lesson.live
    assert lesson.get_latest_revision_as_object().title == NEW_TITLE


def test_revalidates_when_live_changes_without_publish(synced, monkeypatch):
    link, lesson = synced
    lesson.save_revision()  # an editor draft forces the live-row path (R6)
    calls = []
    monkeypatch.setattr("ytsync.sync.revalidate.schedule", lambda: calls.append(1))
    run(link, "v2")
    assert calls  # coalesced into one website refresh by cms.revalidate (2 s window)


def test_hindi_title_is_untouched(synced, series, chapter):
    link, lesson = synced
    ensure_translation(series, "hi", title="YouTube पर भौतिकी")
    ensure_translation(chapter, "hi", title="अध्याय 1")
    hi = ensure_translation(lesson, "hi", title="सरल रेखा में गति (साइट)")
    run(link, "v2")
    hi = LessonPage.objects.get(pk=hi.pk)
    assert hi.title == "सरल रेखा में गति (साइट)"


def test_new_thumbnail_replaces_poster(synced, monkeypatch, django_capture_on_commit_callbacks):
    link, _ = synced
    fetched = []
    monkeypatch.setattr(
        "videos.tasks.fetch_youtube_poster.delay", lambda pk, url="": fetched.append(url)
    )
    item = SyncedItem.objects.get(youtube_id="mocvid00002")
    item.snapshot = {**item.snapshot, "thumbnail": "https://i.ytimg.com/vi/old/hqdefault.jpg"}
    item.save()
    with django_capture_on_commit_callbacks(execute=True):
        run(link)
    assert fetched == ["https://i.ytimg.com/vi/mocvid00002/maxresdefault.jpg"]


def test_duration_follows_youtube(synced):
    link, _ = synced
    video = VideoAsset.objects.get(youtube_id="mocvid00003")
    VideoAsset.objects.filter(pk=video.pk).update(duration_seconds=10)
    run(link)
    assert VideoAsset.objects.get(pk=video.pk).duration_seconds == 840
