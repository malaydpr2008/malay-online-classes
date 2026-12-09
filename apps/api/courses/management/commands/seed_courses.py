"""Seed demo courses (FR-032). Idempotent: existing items (by slug) are left alone.

Run after seed_cms.
"""

from __future__ import annotations

import io
from typing import Any

from django.core.files.images import ImageFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from PIL import Image as PILImage
from wagtail.images.models import Image
from wagtail.models import Locale

from cms.models import HomePage
from cms.site_setup import ensure_translation
from core.seeding import refuse_in_production
from core.translations import translate_copy
from courses import seed_content as content
from courses.models import (
    ChapterPage,
    CourseInstructor,
    CoursePage,
    CourseTag,
    Instructor,
    LearningPath,
    LessonPage,
    PathItem,
    Subject,
    Tag,
)
from courses.site_setup import ensure_courses_index
from courses.totals import recompute


def cover(title: str, colour: tuple[int, int, int]) -> Image:
    """A plain 16:9 cover in the course colour (generated covers are a later slice)."""
    existing = Image.objects.filter(title=title).first()
    if existing:
        return existing
    buffer = io.BytesIO()
    PILImage.new("RGB", (1600, 900), colour).save(buffer, "PNG")
    return Image.objects.create(title=title, file=ImageFile(buffer, name=f"{title}.png"))


class Command(BaseCommand):
    help = "Create demo subjects, tags, an instructor, two courses (en + hi) and a learning path."

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument(
            "--hindi-only",
            nargs="?",
            type=int,
            const=0,
            default=None,
            metavar="N",
            help="Also one-language samples (slice 018d); N adds N Hindi-only courses for timing",
        )

    @transaction.atomic
    def handle(self, *args: Any, **options: Any) -> None:
        refuse_in_production("seed_courses")
        if not HomePage.objects.filter(locale__language_code="en").exists():
            raise CommandError(
                "Run seed_cms first (the courses section lives under the home page)."
            )
        self.en = Locale.objects.get(language_code="en")
        self.hi = Locale.objects.get(language_code="hi")
        index = ensure_courses_index()
        subjects = {item["slug"]: self.subject(item) for item in content.SUBJECTS}
        tags = {item["slug"]: self.tag(item) for item in content.TAGS}
        instructor = self.instructor()
        courses = {
            item["slug"]: self.course(index, item, subjects, tags, instructor)
            for item in content.COURSES
        }
        self.path(courses)
        if options.get("hindi_only") is not None:
            from courses.seed_one_language import seed

            seed(options["hindi_only"])
            self.stdout.write("One-language samples (slice 018d) are in place.")
        self.stdout.write(self.style.SUCCESS("Course seed complete."))

    def translate(self, obj: Any, **fields: Any) -> Any:
        # the copy saving `obj` made (018b), or a new one; Hindi text only while it is untranslated
        return translate_copy(obj, self.hi, **fields)

    def subject(self, item: dict[str, Any]) -> Subject:
        subject = Subject.objects.filter(slug=item["slug"], locale=self.en).first()
        if subject is None:
            subject = Subject.objects.create(
                locale=self.en,
                slug=item["slug"],
                colour=item["colour"],
                icon=item["icon"],
                sort_order=item["sort_order"],
                **item["en"],
            )
        self.translate(subject, **item["hi"])
        return subject

    def tag(self, item: dict[str, Any]) -> Tag:
        tag = Tag.objects.get_or_create(
            slug=item["slug"], locale=self.en, defaults={"name": item["en"]}
        )[0]
        self.translate(tag, name=item["hi"])
        return tag

    def instructor(self) -> Instructor:
        data = content.INSTRUCTOR
        instructor = Instructor.objects.filter(name=data["name"], locale=self.en).first()
        if instructor is None:
            instructor = Instructor.objects.create(locale=self.en, name=data["name"], **data["en"])
        self.translate(instructor, **data["hi"])
        return instructor

    def course(
        self,
        index: Any,
        item: dict[str, Any],
        subjects: dict[str, Subject],
        tags: dict[str, Tag],
        instructor: Instructor,
    ) -> CoursePage:
        page = CoursePage.objects.filter(slug=item["slug"], locale=self.en).first()
        en, hi = item["en"], item["hi"]
        if page is None:
            page = CoursePage(
                live=False,
                slug=item["slug"],
                title=en["title"],
                subtitle=en["subtitle"],
                format=item["format"],
                subject=subjects[item["subject"]],
                level=item["level"],
                content_language=item["content_language"],
                cover=cover(en["title"], item["colour"]),
                cover_alt=en["cover_alt"],
                short_description=en["short_description"],
                about=en["about"],
                outcomes=content.items("outcome", en["outcomes"]),
                prerequisites=content.items("item", en["prerequisites"]),
                audience=content.items("item", en["audience"]),
                featured=item["featured"],
                sort_priority=item["sort_priority"],
            )
            page.course_tags = [CourseTag(tag=tags[slug]) for slug in item["tags"]]
            page.course_instructors = [CourseInstructor(instructor=instructor)]
            index.add_child(instance=page)
            page.save_revision().publish()
        ensure_translation(
            page,
            "hi",
            title=hi["title"],
            subtitle=hi["subtitle"],
            short_description=hi["short_description"],
            cover_alt=hi["cover_alt"],
            about=hi["about"],
            outcomes=content.items("outcome", hi["outcomes"]),
            prerequisites=content.items("item", hi["prerequisites"]),
            audience=content.items("item", hi["audience"]),
        )
        for chapter_data in item["chapters"]:
            chapter = ChapterPage.objects.child_of(page).filter(slug=chapter_data["slug"]).first()
            if chapter is None:
                chapter = ChapterPage(title=chapter_data["en"], slug=chapter_data["slug"])
                page.add_child(instance=chapter)
                chapter.save_revision().publish()
            ensure_translation(chapter, "hi", title=chapter_data["hi"])
            for lesson_data in chapter_data["lessons"]:
                lesson = (
                    LessonPage.objects.child_of(chapter).filter(slug=lesson_data["slug"]).first()
                )
                if lesson is None:
                    lesson = LessonPage(
                        title=lesson_data["en"]["title"],
                        slug=lesson_data["slug"],
                        body=lesson_data["en"]["body"],
                    )
                    chapter.add_child(instance=lesson)
                    lesson.save_revision().publish()
                ensure_translation(lesson, "hi", **lesson_data["hi"])
        recompute(page)
        return page

    def path(self, courses: dict[str, CoursePage]) -> None:
        data = content.PATH
        path = LearningPath.objects.filter(slug=data["slug"], locale=self.en).first()
        if path is None:
            path = LearningPath(
                locale=self.en,
                slug=data["slug"],
                level=data["level"],
                featured=data["featured"],
                cover=cover(data["en"]["title"], data["colour"]),
                **data["en"],
            )
            path.items = [
                PathItem(course=courses[slug], note=note, locale=self.en)
                for (slug, _, _), note in zip(data["courses"], data["notes"]["en"], strict=True)
            ]
            path.save()
            path.save_revision().publish()
        existing = path.get_translation_or_none(self.hi)
        untranslated = existing is None or all(
            getattr(existing, name) == getattr(path, name) for name in data["hi"]
        )
        if untranslated:
            hi = translate_copy(path, self.hi, **data["hi"])
            for item, note in zip(
                hi.items.order_by("sort_order"), data["notes"]["hi"], strict=True
            ):
                item.note = note
                item.save()
            hi.save_revision().publish()
