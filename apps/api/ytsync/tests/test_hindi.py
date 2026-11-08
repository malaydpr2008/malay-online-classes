"""US5: Hindi stays the website's own; YouTube's Hindi only prefills a first draft (FR-021)."""

import pytest

from cms.site_setup import ensure_translation
from courses.models import LessonPage
from ytsync.models import SyncedItem

from .factories import make_link, run

pytestmark = pytest.mark.django_db


@pytest.fixture
def hindi_chapter(series, chapter):
    ensure_translation(series, "hi", title="YouTube पर भौतिकी")
    ensure_translation(chapter, "hi", title="गति")
    return chapter


def hindi_of(youtube_id):
    english = LessonPage.objects.get(video__youtube_id=youtube_id, locale__language_code="en")
    return LessonPage.objects.filter(
        translation_key=english.translation_key, locale__language_code="hi"
    ).first()


def test_prefill_creates_an_unpublished_hindi_draft(hindi_chapter):
    link = make_link(chapter=hindi_chapter)
    result = run(link)
    assert result.summary["hindi"] == 1
    hindi = hindi_of("mocvid00001")
    assert hindi is not None and not hindi.live
    assert hindi.title == "सरल रेखा में गति"
    assert hindi.about_video == "दूरी, विस्थापन और चाल।"
    assert hindi.get_latest_revision_as_object().title == "सरल रेखा में गति"
    assert SyncedItem.objects.get(youtube_id="mocvid00001").hi_prefilled
    assert hindi_of("mocvid00002") is None  # no Hindi on YouTube (empty localizations)
    assert hindi_of("mocvid00003") is None  # no localizations at all


def test_youtube_hindi_is_never_used_again(hindi_chapter):
    link = make_link(chapter=hindi_chapter)
    run(link)
    hindi = hindi_of("mocvid00001")
    hindi.title = "सीधी रेखा में गति (साइट)"
    hindi.save_revision().publish()
    result = run(link, "v5")  # the channel edits its Hindi title
    assert result.summary["hindi"] == 0
    assert LessonPage.objects.get(pk=hindi.pk).title == "सीधी रेखा में गति (साइट)"


def test_existing_hindi_version_is_respected(series, chapter):
    link = make_link(chapter=chapter)
    run(link)  # no Hindi chapter yet: nothing to prefill, retried later
    assert not SyncedItem.objects.get(youtube_id="mocvid00001").hi_prefilled
    ensure_translation(series, "hi", title="YouTube पर भौतिकी")
    ensure_translation(chapter, "hi", title="गति")
    english = LessonPage.objects.get(video__youtube_id="mocvid00001")
    ensure_translation(english, "hi", title="साइट का हिंदी शीर्षक")
    result = run(link)
    assert result.summary["hindi"] == 0
    assert hindi_of("mocvid00001").title == "साइट का हिंदी शीर्षक"
    assert SyncedItem.objects.get(youtube_id="mocvid00001").hi_prefilled


def test_chapter_translated_later_is_prefilled_then(series, chapter):
    link = make_link(chapter=chapter)
    run(link)
    assert hindi_of("mocvid00001") is None
    ensure_translation(series, "hi", title="YouTube पर भौतिकी")
    ensure_translation(chapter, "hi", title="गति")
    result = run(link)
    assert result.summary["hindi"] == 1 and result.units == 3  # no extra YouTube calls


def test_no_translations_at_all_is_noted_once_without_email(
    series, chapter, monkeypatch, django_capture_on_commit_callbacks
):
    from django.core import mail

    from ytsync import sync as engine
    from ytsync.models import ProblemKind, SyncProblem

    real = engine.video_state

    def no_localizations(video_id, resource):
        if resource is not None:
            resource = {k: v for k, v in resource.items() if k != "localizations"}
        return real(video_id, resource)

    monkeypatch.setattr(engine, "video_state", no_localizations)
    link = make_link(chapter=chapter)
    with django_capture_on_commit_callbacks(execute=True):
        run(link)
        run(link)
    notes = SyncProblem.objects.filter(kind=ProblemKind.HINDI_UNREADABLE)
    assert notes.count() == 1 and notes.get().cleared_at is None
    assert mail.outbox == []
    monkeypatch.setattr(engine, "video_state", real)
    run(link)
    assert notes.get().cleared_at is not None
