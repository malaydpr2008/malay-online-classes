"""Video lessons (004 US2-1..4, FR-013..FR-016): kind, duration, markers, captions, public rule."""

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from wagtail.test.utils.form_data import inline_formset, nested_form_data, streamfield
from wagtail_localize.segments.extract import extract_segments

from accounts.tests.test_admin_2fa import make_user
from courses.models import ChapterPage, LessonCaption, LessonPage, LessonTranscript
from courses.public import public_lessons
from videos.models import Status, VideoAsset

from .factories import course, ready_video, site, video_lesson

pytestmark = pytest.mark.django_db
VTT = b"WEBVTT\n\n00:00:01.000 --> 00:00:02.000\nHello\n"


@pytest.fixture
def chapter():
    site()
    page = course(chapters=1, lessons=1, resource_lesson=False)
    return ChapterPage.objects.child_of(page).first()


def test_video_kind_needs_a_video(chapter):
    lesson = LessonPage(title="No video", slug="no-video", kind="video")
    with pytest.raises(ValidationError) as error:
        chapter.add_child(instance=lesson)  # Wagtail runs full_clean()
    assert "video" in error.value.message_dict


def test_duration_comes_from_the_video_and_counts_in_the_course(chapter):
    lesson = video_lesson(chapter, ready_video(duration=754))
    assert lesson.duration_minutes == 13  # 12 min 34 s → 13
    course_page = chapter.get_parent().specific
    course_page.refresh_from_db()
    assert course_page.lesson_count == 2


def test_new_video_duration_updates_lessons_and_totals(chapter):
    video = ready_video(duration=60)
    lesson = video_lesson(chapter, video)
    course_page = chapter.get_parent().specific
    course_page.refresh_from_db()
    before = course_page.total_minutes
    video.duration_seconds = 600
    video.save(update_fields=["duration_seconds", "updated_at"])
    lesson.refresh_from_db()
    course_page.refresh_from_db()
    assert lesson.duration_minutes == 10 and course_page.total_minutes == before + 9


def test_marker_labels_are_translatable_but_times_are_not(chapter):
    markers = [("marker", {"time": 95, "label": "Worked example"})]
    lesson = video_lesson(chapter, ready_video(), markers=markers)
    strings = [s.string.data for s in extract_segments(lesson) if hasattr(s, "string")]
    assert "Worked example" in strings and "95" not in strings
    assert lesson.marker_list == [{"time": 95, "label": "Worked example"}]


def test_captions_are_validated_and_normalised(chapter):
    lesson = video_lesson(chapter, ready_video())
    bad = LessonCaption(page=lesson, language="en",
                        file=SimpleUploadedFile("en.vtt", b"not vtt"))  # fmt: skip
    with pytest.raises(ValidationError, match="starts with"):
        bad.clean()
    windows = b"\xef\xbb\xbf" + VTT.replace(b"\n", b"\r\n")  # BOM + CRLF, as Notepad saves
    good = LessonCaption(page=lesson, language="en", file=SimpleUploadedFile("en.vtt", windows))
    good.clean()
    good.save()
    good.file.open("rb")
    assert good.file.read() == VTT and (good.file.name or "").startswith("captions/")
    srt = LessonCaption(page=lesson, language="hi", file=SimpleUploadedFile("hi.srt", b"1\n"))
    with pytest.raises(ValidationError, match="WebVTT"):
        srt.clean()


def test_transcripts_store_cues_and_text(chapter):
    lesson = video_lesson(chapter, ready_video())
    timed = LessonTranscript(page=lesson, language="en", file=SimpleUploadedFile("en.vtt", VTT))
    timed.clean()
    assert timed.kind == "timed" and timed.cues[0]["text"] == "Hello" and timed.text == "Hello"
    plain = LessonTranscript(page=lesson, language="hi",
                             file=SimpleUploadedFile("hi.txt", "नमस्ते".encode()))  # fmt: skip
    plain.clean()
    assert plain.kind == "plain" and plain.text == "नमस्ते" and plain.cues == []


@pytest.mark.parametrize(
    ("fields", "visible"),
    [
        ({}, True),
        ({"status": Status.PROCESSING, "stream_path": ""}, False),
        ({"status": Status.FAILED, "stream_path": ""}, False),
        ({"provider": "youtube", "youtube_id": "dQw4w9WgXcQ"}, True),
        ({"provider": "youtube", "youtube_id": "dQw4w9WgXcQ", "stream_path": ""}, True),
    ],
)
def test_only_playable_video_lessons_are_public(chapter, fields, visible):
    lesson = video_lesson(chapter, ready_video(**fields))
    slugs = [page.slug for page in public_lessons(chapter.get_parent())]
    assert (lesson.slug in slugs) is visible


# ---- admin form: paste markers, publish guard (US2-2, US2-4) ----------------------------------
def form_for(lesson, user, **changes):
    form_class = LessonPage.get_edit_handler().get_form_class()
    data = nested_form_data({
        "title": lesson.title, "slug": lesson.slug, "kind": "video", "video": lesson.video_id,
        "duration_minutes": lesson.duration_minutes, "markers_paste": "",
        "markers": streamfield([]), "body": streamfield([]),
        "captions": inline_formset([]), "transcripts": inline_formset([]),
        "lesson_resources": inline_formset([]), "comments": inline_formset([]),
        **changes,
    })  # fmt: skip
    return form_class(data, instance=lesson, parent_page=lesson.get_parent(), for_user=user)


@pytest.fixture
def editor():
    return make_user("admin-form@x.com")[0]


def test_pasted_markers_replace_the_markers(chapter, editor):
    lesson = video_lesson(chapter, ready_video(duration=600))
    form = form_for(lesson, editor, markers_paste="05:00 Second\n00:00 First")
    assert form.is_valid(), form.errors
    saved = form.save(commit=False)
    assert [(b.value["time"], b.value["label"]) for b in saved.markers] == [
        (0, "First"),
        (300, "Second"),
    ]


def test_bad_marker_lines_are_reported(chapter, editor):
    lesson = video_lesson(chapter, ready_video(duration=600))
    form = form_for(lesson, editor, markers_paste="00:00 Intro\n11:00 Too late")
    assert not form.is_valid()
    assert "line 2: 11:00 is after the end of the video (10:00)" in form.errors["markers_paste"]


def test_publishing_waits_for_the_video(chapter, editor):
    processing = VideoAsset.objects.create(title="busy", status=Status.PROCESSING)
    lesson = video_lesson(chapter, ready_video())
    form = form_for(lesson, editor, video=processing.pk, **{"action-publish": "action-publish"})
    assert not form.is_valid()
    assert "still processing" in str(form.errors["video"])
    draft = form_for(lesson, editor, video=processing.pk)  # saving a draft is fine
    assert draft.is_valid(), draft.errors
