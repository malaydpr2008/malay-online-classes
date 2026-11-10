"""Seed demo videos (004 FR-031). Idempotent; run after seed_courses, where ffmpeg is installed
(`just seed-videos` runs it in the worker-video container).

Creates: a generated 20 s clip processed to Ready, a YouTube video, and a bilingual series course
"Shapes on video" with a self-hosted lesson (markers, en/hi captions, Hindi transcript) and a
YouTube lesson.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from wagtail.models import Locale

from cms.site_setup import ensure_translation
from core.seeding import refuse_in_production
from courses.management.commands.seed_courses import cover
from courses.models import (
    ChapterPage,
    CoursePage,
    LessonCaption,
    LessonPage,
    LessonTranscript,
    Subject,
)
from courses.site_setup import ensure_courses_index
from courses.totals import recompute
from videos import pipeline
from videos.models import Provider, Status, VideoAsset
from videos.vtt import parse_transcript

CLIP_TITLE = "Demo · Shapes (generated test clip)"
YOUTUBE_TITLE = "Demo · Big Buck Bunny (YouTube)"
YOUTUBE_SECONDS = 634.0
COURSE_SLUG = "shapes-on-video"
MASTERCLASS_SLUG = "thinking-with-shapes"
OPTIONS = {
    "theme": "default",
    "spacing": "md",
    "width": "default",
    "anchor_id": "",
    "visible_on": "all",
}

CAPTIONS = {
    "en": "WEBVTT\n\n00:00:00.500 --> 00:00:04.000\nToday we look at simple shapes.\n\n"
    "00:00:05.000 --> 00:00:10.000\nA square has four equal sides.\n\n"
    "00:00:12.000 --> 00:00:18.000\nLet us sum up what we saw.\n",
    "hi": "WEBVTT\n\n00:00:00.500 --> 00:00:04.000\nआज हम सरल आकृतियाँ देखेंगे।\n\n"
    "00:00:05.000 --> 00:00:10.000\nवर्ग की चारों भुजाएँ बराबर होती हैं।\n\n"
    "00:00:12.000 --> 00:00:18.000\nआइए, जो देखा उसे दोहराएँ।\n",
}
MARKERS = {
    "en": [(0, "Introduction"), (5, "Squares"), (12, "Summary")],
    "hi": [(0, "परिचय"), (5, "वर्ग"), (12, "सारांश")],
}


def markers(language: str) -> list[tuple[str, dict[str, Any]]]:
    return [("marker", {"time": t, "label": label}) for t, label in MARKERS[language]]


class Command(BaseCommand):
    help = "Create demo videos and a video course (en + hi). Needs ffmpeg."

    def handle(self, *args: Any, **options: Any) -> None:
        refuse_in_production("seed_videos")
        clip = self.clip()
        youtube = self.youtube()
        self.course(clip, youtube)
        self.masterclass(clip)
        self.stdout.write(
            self.style.SUCCESS(f"videos ready: #{clip.pk} (self), #{youtube.pk} (YouTube)")
        )

    def clip(self) -> VideoAsset:
        video = VideoAsset.objects.filter(title=CLIP_TITLE).first()
        if video and video.status == Status.READY:
            return video
        if not shutil.which("ffmpeg"):
            raise CommandError("ffmpeg is not installed: run `just seed-videos` (worker-video).")
        video = video or VideoAsset.objects.create(title=CLIP_TITLE)
        target = Path(settings.VIDEO_ORIGINALS_ROOT) / str(video.pk) / "shapes.mp4"
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as scratch:
            made = Path(scratch) / "shapes.mp4"
            subprocess.run(  # noqa: S603 (fixed arguments)
                ["ffmpeg", "-v", "error", "-y",  # noqa: S607
                 "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=25:duration=20",
                 "-f", "lavfi", "-i", "sine=frequency=330:duration=20",
                 "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                 "-c:a", "aac", "-shortest", str(made)],
                check=True,
            )  # fmt: skip
            shutil.move(str(made), target)
        video.original_path = f"{video.pk}/shapes.mp4"
        video.original_name = "shapes.mp4"
        video.size_bytes = target.stat().st_size
        video.status = Status.UPLOADED
        video.save()
        pipeline.run(video.pk)
        video.refresh_from_db()
        if video.status != Status.READY:
            raise CommandError(f"the demo clip failed to process: {video.error}")
        return video

    def youtube(self) -> VideoAsset:
        video, _ = VideoAsset.objects.get_or_create(
            title=YOUTUBE_TITLE,
            defaults={"provider": Provider.YOUTUBE, "youtube_id": settings.SEED_YOUTUBE_ID,
                      "status": Status.READY, "duration_seconds": YOUTUBE_SECONDS},
        )  # fmt: skip
        return video

    def course(self, clip: VideoAsset, youtube: VideoAsset) -> CoursePage:
        en = Locale.objects.get(language_code="en")
        page = CoursePage.objects.filter(slug=COURSE_SLUG, locale=en).first()
        if page is None:
            subject = Subject.objects.filter(slug="mathematics", locale=en).first()
            if subject is None:
                raise CommandError("run seed_courses first (needs the Mathematics subject)")
            page = CoursePage(
                title="Shapes on video", slug=COURSE_SLUG, format="series", level="beginner",
                content_language="bilingual", subject=subject,
                cover=cover("Shapes on video cover", (27, 94, 140)), cover_alt="Coloured shapes",
                short_description="A short video lesson about shapes, with chapters and captions.",
                outcomes=[("outcome", text) for text in
                          ["Name simple shapes", "Spot equal sides", "Use chapter markers",
                           "Follow along with captions"]],
            )  # fmt: skip
            ensure_courses_index().add_child(instance=page)
            page.save_revision().publish()
        ensure_translation(
            page,
            "hi",
            title="वीडियो में आकृतियाँ",
            short_description="आकृतियों पर एक छोटा वीडियो पाठ, अध्याय और कैप्शन के साथ।",
        )
        chapter = ChapterPage.objects.child_of(page).filter(slug="watch").first()
        if chapter is None:
            chapter = ChapterPage(title="Watch", slug="watch")
            page.add_child(instance=chapter)
            chapter.save_revision().publish()
        ensure_translation(chapter, "hi", title="देखें")
        self.lesson(chapter, "shapes-video", "Shapes in 20 seconds", "20 सेकंड में आकृतियाँ", clip,
                    captions=True)  # fmt: skip
        embed = [{"type": "video", "value": {"provider": "library", "video": clip.pk,
                  "title": "The shapes clip, embedded", "caption": "A library video in a lesson body"}}]  # fmt: skip
        self.lesson(chapter, "big-buck-bunny", "An open movie on YouTube", "YouTube पर एक ओपन मूवी",
                    youtube, body=embed)  # fmt: skip
        if page.trailer_id is None:  # course trailer (US5)
            page.trailer = clip
            page.save_revision().publish()
        recompute(page)
        return page

    def masterclass(self, clip: VideoAsset) -> CoursePage:
        """One masterclass (US4): one chapter, one video lesson with markers and notes."""
        en = Locale.objects.get(language_code="en")
        page = CoursePage.objects.filter(slug=MASTERCLASS_SLUG, locale=en).first()
        if page is None:
            subject = Subject.objects.get(slug="mathematics", locale=en)
            page = CoursePage(
                title="Thinking with shapes", slug=MASTERCLASS_SLUG, format="masterclass",
                level="all", content_language="bilingual", subject=subject,
                cover=cover("Thinking with shapes cover", (91, 33, 182)), cover_alt="Shapes on a board",
                short_description="A masterclass in one sitting: how shapes help us reason.",
                outcomes=[("outcome", text) for text in
                          ["See shapes everywhere", "Reason about sides", "Explain a proof",
                           "Use chapters to revise"]],
            )  # fmt: skip
            ensure_courses_index().add_child(instance=page)
            page.save_revision().publish()
        ensure_translation(page, "hi", title="आकृतियों से सोचना",
                           short_description="एक बैठक में मास्टरक्लास: आकृतियाँ सोचने में कैसे मदद करती हैं।")  # fmt: skip
        chapter = ChapterPage.objects.child_of(page).first()
        if chapter is None:
            chapter = ChapterPage(title="Masterclass", slug="masterclass")
            page.add_child(instance=chapter)
            chapter.save_revision().publish()
        ensure_translation(chapter, "hi", title="मास्टरक्लास")
        notes = [{"type": "rich_text", "value": {"body": "<h2>Before you watch</h2><p>Have paper and a"
                  " pencil ready: pause at each chapter and draw along.</p>", "options": OPTIONS}}]  # fmt: skip
        self.lesson(chapter, "full-session", "The full session", "पूरा सत्र", clip, captions=True,
                    body=notes)  # fmt: skip
        recompute(page)
        return page

    def lesson(self, chapter: ChapterPage, slug: str, title: str, hindi: str, video: VideoAsset,
               captions: bool = False, body: list[Any] | None = None) -> None:  # fmt: skip
        lesson = LessonPage.objects.child_of(chapter).filter(slug=slug).first()
        if lesson is None:
            lesson = LessonPage(title=title, slug=slug, kind="video", video=video,
                                markers=markers("en"), body=body or [])  # fmt: skip
            chapter.add_child(instance=lesson)
            lesson.save_revision().publish()
        if captions and not LessonCaption.objects.filter(page=lesson).exists():
            for language, text in CAPTIONS.items():
                caption = LessonCaption(page=lesson, language=language)
                caption.file.save(f"{language}.vtt", ContentFile(text.encode()), save=False)
                caption.save()
            parsed = parse_transcript(CAPTIONS["hi"].encode(), "hi.vtt")
            transcript = LessonTranscript(page=lesson, language="hi", kind=parsed["kind"],
                                          cues=parsed["cues"], text=" ".join(
                                              cue["text"] for cue in parsed["cues"]))  # fmt: skip
            transcript.file.save("hi.vtt", ContentFile(CAPTIONS["hi"].encode()), save=False)
            transcript.save()
        ensure_translation(lesson, "hi", title=hindi, markers=markers("hi"))
