"""Lesson API with a video (004 contracts/videos-api.md, SC-008): Playable, tracks, fallbacks."""

import json

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client

from courses.models import ChapterPage, LessonCaption, LessonTranscript
from videos.models import Status

from .factories import course, ready_video, site, translate_course, video_lesson

pytestmark = pytest.mark.django_db
VTT = b"WEBVTT\n\n00:00:01.000 --> 00:00:04.000\nWelcome\n"


def get(lesson="video-lesson", locale="en"):
    return Client().get(f"/api/v1/courses/algebra-basics/lessons/{lesson}/", {"locale": locale})


@pytest.fixture
def lesson():
    site()
    page = course(chapters=1, lessons=1, resource_lesson=False)
    chapter = ChapterPage.objects.child_of(page).first()
    video = ready_video(
        original_path="9/secret-original.mov", thumbnails_path="videos/tok/thumbnails.vtt"
    )
    markers = [
        ("marker", {"time": 0, "label": "Intro"}),
        ("marker", {"time": 95, "label": "Example"}),
    ]
    item = video_lesson(chapter, video, markers=markers)
    for language in ("en", "hi"):
        caption = LessonCaption(page=item, language=language,
                                file=SimpleUploadedFile(f"{language}.vtt", VTT))  # fmt: skip
        caption.clean()
        caption.save()
    return item


def test_video_lesson_carries_its_playable(lesson):
    body = get().json()["lesson"]
    video = body["video"]
    assert body["kind"] == "video" and video["provider"] == "self"
    assert video["hls_url"] == "/media/videos/tok/master.m3u8"
    assert video["markers"] == [{"time": 0, "label": "Intro"}, {"time": 95, "label": "Example"}]
    assert [c["language"] for c in video["captions"]] == ["en", "hi"]
    assert video["captions"][0]["label"] == "English"
    assert video["captions"][0]["src"].startswith("/media/captions/")
    # no transcript uploaded: the English captions are the transcript
    assert video["transcript"] == {"language": "en", "fallback": False, "kind": "timed",
                                   "cues": [{"start": 1.0, "end": 4.0, "text": "Welcome"}],
                                   "text": None}  # fmt: skip
    assert "secret-original" not in json.dumps(body)


def test_hindi_page_labels_tracks_in_hindi_and_prefers_hindi_transcript(lesson):
    translate_course(lesson.get_parent().get_parent().specific)
    LessonTranscript.objects.create(page=lesson, language="hi", kind="plain", text="नमस्ते",
                                    file=SimpleUploadedFile("hi.txt", "नमस्ते".encode()))  # fmt: skip
    video = get(locale="hi").json()["lesson"]["video"]
    assert [c["label"] for c in video["captions"]] == ["अंग्रेज़ी", "हिन्दी"]
    assert video["transcript"]["language"] == "hi" and video["transcript"]["kind"] == "plain"
    assert video["transcript"]["text"] == "नमस्ते"


def test_transcript_falls_back_to_english(lesson):
    LessonCaption.objects.filter(page=lesson, language="hi").delete()
    transcript = get(locale="hi").json()["lesson"]["video"]["transcript"]
    assert transcript["language"] == "en" and transcript["fallback"] is True


def test_article_lessons_have_no_video(lesson):
    assert get("lesson-1-1").json()["lesson"]["video"] is None


@pytest.mark.parametrize("change", ["processing", "failed", "draft"])
def test_unplayable_or_draft_video_lessons_are_not_served(lesson, change):
    video = lesson.video
    if change == "draft":
        lesson.unpublish()
    else:
        video.status = Status.PROCESSING if change == "processing" else Status.FAILED
        video.stream_path = ""
        video.save()
    assert get().status_code == 404
