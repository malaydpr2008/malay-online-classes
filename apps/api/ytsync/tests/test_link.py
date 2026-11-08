"""US1: linking a playlist to a course or chapter (FR-001 to FR-003)."""

import pytest

from courses.models import ChapterPage, LessonPage
from courses.tests.factories import course
from ytsync import services
from ytsync.models import PlaylistLink, SyncRun, Trigger
from ytsync.services import SyncRuleError

from .factories import PL, lessons

URL = f"https://www.youtube.com/playlist?list={PL}"
pytestmark = pytest.mark.django_db


def test_link_chapter_checks_and_syncs(series, chapter, editor, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        link = services.link(user=editor, url=URL, chapter=chapter)
    assert link.playlist_id == PL and link.title == "Physics on YouTube"
    assert link.linked_by == editor
    check = SyncRun.objects.get(trigger=Trigger.LINK)
    assert check.units == 1 and check.link == link
    assert len(lessons(chapter)) == 3  # the first sync ran
    assert LessonPage.objects.live().descendant_of(series).count() == 0


def test_link_course_with_landing_chapter(series, editor):
    second = ChapterPage.objects.child_of(series).order_by("path").last()
    link = services.link(user=editor, url=URL, course=series, landing_chapter=second)
    assert link.landing_chapter == second and link.course == series


@pytest.mark.parametrize(
    ("url", "message"),
    [
        ("https://example.com/x", "Enter a YouTube playlist link"),
        ("https://www.youtube.com/watch?v=mocvid00001", "Enter a YouTube playlist link"),
    ],
)
def test_invalid_links_refused(series, chapter, editor, url, message):
    with pytest.raises(SyncRuleError, match=message):
        services.link(user=editor, url=url, chapter=chapter)
    assert not PlaylistLink.objects.exists()


@pytest.mark.parametrize("variant", ["unreadable", "key_invalid"])
def test_unreadable_playlist_refused(series, chapter, editor, variant):
    with pytest.raises(SyncRuleError):
        services.link(user=editor, url=URL, chapter=chapter, variant=variant)
    assert not PlaylistLink.objects.exists()
    assert SyncRun.objects.get().units == 1


def test_unknown_playlist_refused(series, chapter, editor):
    with pytest.raises(SyncRuleError, match="can't be read"):
        services.link(user=editor, url="https://youtube.com/playlist?list=PLunknown0000",
                      chapter=chapter)  # fmt: skip


def test_duplicate_playlist_names_where(series, chapter, editor):
    services.link(user=editor, url=URL, chapter=chapter)
    other = course("Other", "other-series", chapters=1, format="series")
    with pytest.raises(SyncRuleError, match='chapter "Chapter 1" of "Physics on YouTube"'):
        services.link(user=editor, url=URL, course=other)


def test_course_and_chapter_links_are_exclusive(series, chapter, editor):
    services.link(user=editor, url=URL, chapter=chapter)
    with pytest.raises(SyncRuleError, match="already has playlists"):
        services.link(
            user=editor, url="https://youtube.com/playlist?list=PLmocDemo02", course=series
        )


def test_chapter_refused_when_course_linked(series, chapter, editor):
    services.link(user=editor, url=URL, course=series)
    with pytest.raises(SyncRuleError, match="whole course"):
        services.link(user=editor, url="https://youtube.com/playlist?list=PLmocDemo02",
                      chapter=chapter)  # fmt: skip


@pytest.mark.parametrize("fmt", ["text", "masterclass"])
def test_only_series_courses(pages, editor, fmt):
    other = course(
        "Other", f"other-{fmt}", chapters=1, lessons=0, resource_lesson=False, format=fmt
    )
    with pytest.raises(SyncRuleError, match="Only series"):
        services.link(user=editor, url=URL, course=other)


def test_landing_chapter_must_belong_to_course(series, editor):
    other = course("Other", "other-series", chapters=1, format="series")
    foreign = ChapterPage.objects.child_of(other).get()
    with pytest.raises(SyncRuleError, match="landing chapter"):
        services.link(user=editor, url=URL, course=series, landing_chapter=foreign)


def test_no_key_refuses_linking(series, chapter, editor, settings):
    settings.YOUTUBE_FIXTURES = False
    settings.YOUTUBE_API_KEY = ""
    with pytest.raises(SyncRuleError, match="No YouTube key"):
        services.link(user=editor, url=URL, chapter=chapter)
