"""Builders for course tests: taxonomy, a course tree, translations, documents."""

from __future__ import annotations

import io
from typing import Any

from django.core.files.base import ContentFile
from django.core.files.images import ImageFile
from PIL import Image as PILImage
from wagtail.documents.models import Document
from wagtail.images.models import Image
from wagtail.models import Locale

from cms.site_setup import ensure_translation
from cms.tests.factories import OPTIONS, build_site
from courses.models import (
    ChapterPage,
    CourseInstructor,
    CoursePage,
    CourseTag,
    Instructor,
    LessonPage,
    Subject,
    Tag,
)
from courses.site_setup import ensure_courses_index

OUTCOMES = [
    {"type": "outcome", "value": text}
    for text in ("Solve equations", "Plot graphs", "Use formulas", "Check answers")
]


def make_image(width: int = 1600, height: int = 900) -> Image:
    buffer = io.BytesIO()
    PILImage.new("RGB", (width, height), (11, 27, 63)).save(buffer, "PNG")
    return Image.objects.create(title="cover", file=ImageFile(buffer, name="cover.png"))


def make_document(title: str = "Worksheet", name: str = "worksheet.pdf") -> Document:
    return Document.objects.create(title=title, file=ContentFile(b"%PDF-1.4 test", name=name))


def rich_text(html: str) -> dict[str, Any]:
    return {"type": "rich_text", "value": {"body": html, "options": OPTIONS}}


def words(count: int) -> str:
    return " ".join(["word"] * count)


def subject(name: str = "Mathematics", slug: str = "mathematics", **extra: Any) -> Subject:
    found = Subject.objects.filter(slug=slug, locale__language_code="en").first()
    if found:
        return found
    locale = Locale.objects.get(language_code="en")
    return Subject.objects.create(name=name, slug=slug, locale=locale, **extra)


def tag(name: str = "Board exam", slug: str = "board-exam") -> Tag:
    locale = Locale.objects.get(language_code="en")
    return Tag.objects.get_or_create(slug=slug, locale=locale, defaults={"name": name})[0]


def instructor(name: str = "Asha Verma") -> Instructor:
    locale = Locale.objects.get(language_code="en")
    return Instructor.objects.get_or_create(
        name=name, locale=locale, defaults={"title": "Maths teacher", "bio": "Teaches maths."}
    )[0]


def site() -> dict[str, Any]:
    pages = build_site()
    pages["index"] = ensure_courses_index()
    return pages


def course(
    title: str = "Algebra basics",
    slug: str = "algebra-basics",
    *,
    chapters: int = 3,
    lessons: int = 2,
    resource_lesson: bool = True,
    publish: bool = True,
    words_per_lesson: int = 400,
    **fields: Any,
) -> CoursePage:
    """A course under the courses section: chapters of article lessons (+1 resource lesson)."""
    from courses.public import courses_index

    index = courses_index() or ensure_courses_index()
    values: dict[str, Any] = {
        "format": "text",
        "level": "beginner",
        "content_language": "en",
        "short_description": f"{title} for everyone",
        "outcomes": OUTCOMES,
        "cover_alt": "A blackboard",
        **fields,
    }
    values.setdefault("subject", subject())
    values.setdefault("cover", make_image())
    page = CoursePage(title=title, slug=slug, live=False, **values)
    page.course_tags = [CourseTag(tag=tag())]
    page.course_instructors = [CourseInstructor(instructor=instructor())]
    index.add_child(instance=page)
    revision = page.save_revision()
    for c in range(1, chapters + 1):
        chapter = ChapterPage(title=f"Chapter {c}", slug=f"chapter-{c}")
        page.add_child(instance=chapter)
        chapter.save_revision().publish()
        for n in range(1, lessons + 1):
            body = [rich_text(f"<h2>Part {n}</h2><p>{words(words_per_lesson)}</p>")]
            lesson = LessonPage(title=f"Lesson {c}.{n}", slug=f"lesson-{c}-{n}", body=body)
            chapter.add_child(instance=lesson)
            lesson.save_revision().publish()
        if resource_lesson and c == chapters:
            lesson = LessonPage(
                title="Worksheet", slug="worksheet", kind="resource", duration_minutes=5
            )
            chapter.add_child(instance=lesson)
            lesson.save_revision().publish()
    if publish:
        revision.publish()
    page.refresh_from_db()
    return page


def translate_course(page: CoursePage, title: str = "बीजगणित की बुनियाद") -> CoursePage:
    """Hindi course + every chapter and lesson (as a translator would, research R5)."""
    hi = ensure_translation(page, "hi", title=title, short_description="सबके लिए बीजगणित")
    for chapter in ChapterPage.objects.child_of(page).filter(locale__language_code="en"):
        ensure_translation(chapter, "hi", title=f"अध्याय {chapter.title.split()[-1]}")
        for lesson in LessonPage.objects.child_of(chapter):
            ensure_translation(lesson, "hi", title=f"पाठ {lesson.title.split()[-1]}")
    hi.refresh_from_db()
    return hi


__all__ = [
    "OPTIONS",
    "OUTCOMES",
    "course",
    "make_document",
    "make_image",
    "site",
    "translate_course",
]


def ready_video(title: str = "Lecture", duration: float = 754.0, **fields: Any) -> Any:
    """A processed, playable self-hosted video (slice 004)."""
    from videos.models import Status, VideoAsset

    values: dict[str, Any] = {"status": Status.READY, "stream_path": "videos/tok", "width": 1280,
                              "height": 720, "duration_seconds": duration, **fields}  # fmt: skip
    return VideoAsset.objects.create(title=title, **values)


def video_lesson(chapter: Any, video: Any, slug: str = "video-lesson", **fields: Any) -> LessonPage:
    lesson = LessonPage(title=fields.pop("title", "Watch this"), slug=slug, kind="video",
                        video=video, **fields)  # fmt: skip
    chapter.add_child(instance=lesson)
    lesson.save_revision().publish()
    lesson.refresh_from_db()
    return lesson
