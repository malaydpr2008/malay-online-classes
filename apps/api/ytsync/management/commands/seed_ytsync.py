"""Demo data for slice 007a (quickstart.md, E2E). Development and CI only. Idempotent.

Makes the series course `physics-on-youtube` (en + hi) with a chapter linked to the recorded
playlist `PLmocDemo01`, syncs it from the recorded responses (base variant, so a re-run restores
the original titles), and publishes the first lesson. Run after seed_courses.
"""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from wagtail.models import Locale

from cms.site_setup import ensure_translation
from core.seeding import refuse_in_production
from courses.management.commands.seed_courses import cover
from courses.models import ChapterPage, CoursePage, LessonPage, Subject
from courses.site_setup import ensure_courses_index
from courses.totals import recompute
from ytsync.models import PlaylistLink, SyncedItem, Trigger
from ytsync.sync import run

COURSE_SLUG = "physics-on-youtube"
PLAYLIST = "PLmocDemo01"


class Command(BaseCommand):
    help = "Seed a course synced from a recorded YouTube playlist (development and CI only)"

    def handle(self, *args: Any, **options: Any) -> None:
        refuse_in_production("seed_ytsync")
        if getattr(settings, "MOC_ENFORCE_PROD_CHECKS", False) or not settings.YOUTUBE_FIXTURES:
            raise CommandError("seed_ytsync needs YOUTUBE_FIXTURES (development and CI only)")
        chapter = self.chapter()
        link = PlaylistLink.objects.filter(playlist_id=PLAYLIST).first()
        if link is None:
            link = PlaylistLink.objects.create(playlist_id=PLAYLIST, chapter=chapter)
        result = run(link, trigger=Trigger.MANUAL)
        self.stdout.write(
            f"Synced {PLAYLIST}: {result.outcome}, {result.units} units, {result.summary}"
        )
        first = SyncedItem.objects.filter(link=link, youtube_id="mocvid00001").first()
        if first and first.lesson_id:
            lesson = LessonPage.objects.get(pk=first.lesson_id)
            if not lesson.live or lesson.has_unpublished_changes:
                lesson.get_latest_revision().publish()
        recompute(chapter.get_parent())
        self.stdout.write(self.style.SUCCESS(f"Course /courses/{COURSE_SLUG} ready"))

    def chapter(self) -> ChapterPage:
        en = Locale.objects.get(language_code="en")
        page = CoursePage.objects.filter(slug=COURSE_SLUG, locale=en).first()
        if page is None:
            subject = Subject.objects.filter(slug="mathematics", locale=en).first()
            if subject is None:
                raise CommandError("Run seed_courses first (needs the Mathematics subject)")
            page = CoursePage(
                title="Physics on YouTube", slug=COURSE_SLUG, format="series", level="beginner",
                content_language="bilingual", subject=subject,
                cover=cover("Physics on YouTube cover", (180, 83, 9)),
                cover_alt="Arrows showing motion",
                short_description="Motion in short videos, in step with a YouTube playlist.",
                outcomes=[("outcome", text) for text in
                          ["Tell distance from displacement", "Read motion graphs",
                           "Use the equations of motion", "Explain acceleration"]],
            )  # fmt: skip
            ensure_courses_index().add_child(instance=page)
            page.save_revision().publish()
        ensure_translation(page, "hi", title="YouTube पर भौतिकी",
                           short_description="छोटे वीडियो में गति, YouTube प्लेलिस्ट के साथ।")  # fmt: skip
        chapter = ChapterPage.objects.child_of(page).filter(slug="motion").first()
        if chapter is None:
            chapter = ChapterPage(title="Motion", slug="motion")
            page.add_child(instance=chapter)
            chapter.save_revision().publish()
        ensure_translation(chapter, "hi", title="गति")
        return chapter
