"""One-language demo content (slice 018d quickstart § 1; dev/CI only, `seed_courses --hindi-only`).

Idempotent: items found by slug are left alone. Creates a Hindi-only page `/hindi-sample`, an
English-only page `/english-sample`, a Hindi-only subject `kala`, and under it a Hindi-only course
`hindi-sample-course` and a bilingual course `mixed-sample` whose Hindi version has one more lesson
(`hindi-only-lesson`, in the middle). With a volume N: N generated Hindi-only courses `hi-vol-NNN`
(3 lessons each) and N/2 Hindi-only lessons spread over the bilingual courses (research R11: timing
at volume).

The samples sit in their own subject at level "intermediate" so the demo courses' lists, counts and
reading order (which other E2E tests check) stay as they were.
"""

from __future__ import annotations

from typing import Any

from wagtail.models import Locale, Page

from cms.models import HomePage, StandardPage
from cms.site_setup import ensure_translation
from courses import seed_content as content
from courses.models import ChapterPage, CoursePage, CoursesIndexPage, LessonPage, Subject
from courses.totals import recompute

TEXT = (
    "<p>यह पाठ केवल हिंदी में लिखा गया है। अंग्रेज़ी पढ़ने वाले भी इसे देख सकते हैं, "
    "और पेज बताता है कि यह किस भाषा में है।</p>"
)


def _cover(title: str) -> Any:
    from courses.management.commands.seed_courses import cover

    return cover(title, (230, 126, 34))


# Real lesson text: a generic sample sits close to any query in meaning search (slice 010: a
# nonsense query matched "A course with one lesson written only in Hindi" at 0.834 ≥ SEMANTIC_MIN).
MIXED_LESSONS = [
    (
        "Mixing poster colours",
        "<p>Put a drop of yellow on the palette and add blue little by "
        "little until you get a leaf green. Red and yellow make orange; red and blue make purple. "
        "Clean the brush in water between colours so they stay bright.</p>",
    ),
    (
        "Shading a mango",
        "<p>Draw the mango's outline lightly in pencil. Paint the whole fruit "
        "yellow, then add orange on the side away from the light and a thin green line near the "
        "stem. Let each layer dry before the next one.</p>",
    ),
]


def _hi() -> Locale:
    return Locale.objects.get(language_code="hi")


def _publish(parent: Page, page: Page) -> Page:
    parent.add_child(instance=page)
    page.save_revision().publish()
    page.refresh_from_db()
    return page


def _page(language: str, slug: str, title: str) -> None:
    home = HomePage.objects.get(locale__language_code=language)
    if StandardPage.objects.child_of(home).filter(slug=slug).exists():
        return
    locale = Locale.objects.get(language_code=language)
    _publish(home, StandardPage(title=title, slug=slug, locale=locale, body=[content.rich(TEXT)]))


def _lesson(chapter: Page, slug: str, title: str, *, after: Page | None = None) -> None:
    if LessonPage.objects.filter(slug=slug, locale=_hi()).descendant_of(chapter).exists():
        return
    lesson = LessonPage(title=title, slug=slug, locale=_hi(), body=[content.rich(TEXT * 8)])
    if after is not None:
        after.add_sibling(pos="right", instance=lesson)
        lesson.save_revision().publish()
    else:
        _publish(chapter, lesson)


def _course(slug: str, title: str, lessons: int, subject: Subject) -> CoursePage:
    index = CoursesIndexPage.objects.get(locale__language_code="hi")
    found = CoursePage.objects.filter(slug=slug, locale=_hi()).first()
    if found is not None:
        return found
    course = CoursePage(
        title=title, slug=slug, locale=_hi(), live=False, format="text", level="intermediate",
        content_language="hi", short_description="हिंदी में सीखें, सबके लिए", subject=subject,
        cover=_cover(title), cover_alt="केसरिया कवर",
        outcomes=content.items("outcome", ["समझें", "अभ्यास करें", "जांचें", "आगे बढ़ें"]),
    )  # fmt: skip
    index.add_child(instance=course)
    revision = course.save_revision()
    chapter = _publish(course, ChapterPage(title="अध्याय 1", slug="adhyay-1", locale=_hi()))
    for n in range(1, lessons + 1):
        _lesson(chapter, f"path-{n}", f"पाठ {n}")
    revision.publish()
    course.refresh_from_db()
    recompute(course)
    return course


def _hindi_version_lesson(course: CoursePage, slug: str, title: str, position: int) -> None:
    """A lesson only the Hindi version of a bilingual course has, after its `position`-th lesson."""
    hindi = CoursePage.objects.filter(translation_key=course.translation_key, locale=_hi()).first()
    if hindi is None:
        return
    lessons = list(LessonPage.objects.descendant_of(hindi).order_by("path"))
    if not lessons:
        return
    anchor = lessons[min(position, len(lessons) - 1)]
    _lesson(anchor.get_parent(), slug, title, after=anchor)
    recompute(hindi)


def _subject() -> Subject:
    found = Subject.objects.filter(slug="kala", locale=_hi()).first()
    if found is not None:
        return found
    return Subject.objects.create(name="कला", slug="kala", locale=_hi(), colour="saffron",
                                  icon="palette", sort_order=90)  # fmt: skip


def _mixed(subject: Subject) -> CoursePage:
    """A bilingual course; its Hindi version has a lesson the English one lacks (Clarifications
    Q1)."""
    index = CoursesIndexPage.objects.get(locale__language_code="en")
    english = CoursePage.objects.filter(slug="mixed-sample", locale__language_code="en").first()
    if english is None:
        english = CoursePage(
            title="Drawing with colour", slug="mixed-sample", live=False, format="text",
            level="intermediate", content_language="en", subject=subject,
            cover=_cover("Drawing with colour"), cover_alt="Saffron cover",
            short_description="Mix poster colours, shade a mango and paint a village landscape",
            outcomes=content.items("outcome", ["Mix secondary colours", "Shade round shapes",
                                               "Paint light and shadow", "Plan a landscape"]),
        )  # fmt: skip
        index.add_child(instance=english)
        revision = english.save_revision()
        chapter = _publish(english, ChapterPage(title="Chapter 1", slug="chapter-1"))
        for n, (title, text) in enumerate(MIXED_LESSONS, start=1):
            lesson = LessonPage(title=title, slug=f"lesson-{n}", body=[content.rich(text * 3)])
            _publish(chapter, lesson)
        revision.publish()
        english.refresh_from_db()
    hindi = ensure_translation(english, "hi", title="रंगों से चित्र बनाना")
    for chapter in ChapterPage.objects.child_of(english):
        ensure_translation(chapter, "hi", title="अध्याय 1")
        for lesson in LessonPage.objects.child_of(chapter):
            ensure_translation(lesson, "hi", title=f"पाठ {lesson.slug[-1]}")
    _hindi_version_lesson(english, "hindi-only-lesson", "केवल हिंदी पाठ", 0)
    recompute(hindi)
    return english


def seed(volume: int = 0) -> dict[str, Any]:
    _page("hi", "hindi-sample", "केवल हिंदी पेज")
    _page("en", "english-sample", "English only page")
    subject = _subject()
    _course("hindi-sample-course", "केवल हिंदी कोर्स", 2, subject)
    _mixed(subject)
    bilingual = list(CoursePage.objects.filter(locale__language_code="en").order_by("pk"))
    for n in range(1, volume + 1):
        _course(f"hi-vol-{n:03}", f"हिंदी कोर्स {n}", 3, subject)
    for n in range(1, volume // 2 + 1):
        if bilingual:
            course = bilingual[n % len(bilingual)]
            _hindi_version_lesson(course, f"hi-vol-lesson-{n:03}", f"हिंदी पाठ {n}", n)
    return {"volume": volume}
