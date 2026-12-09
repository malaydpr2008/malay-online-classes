"""One-language content of every kind, for the two-way language rule (slice 018d T004).

Builders, importable from any app's tests; `core/tests/conftest.py` exposes them as fixtures. Each
builder creates content in one language only (no version in the other), as an editor would by
writing in that language's tree, unless its name says otherwise.
"""

from __future__ import annotations

from typing import Any

from wagtail.models import Locale, Page

from cms.models import StandardPage
from cms.site_setup import ensure_translation
from cms.tests.factories import rich_text
from courses.models import (
    ChapterPage,
    CoursePage,
    CoursesIndexPage,
    LearningPath,
    LessonPage,
    PathItem,
    Subject,
)
from courses.tests.factories import course, make_image, ready_video, site, translate_course, words
from courses.tests.factories import subject as english_subject

HINDI_OUTCOMES = [
    {"type": "outcome", "value": text}
    for text in ("समीकरण हल करें", "ग्राफ़ बनाएं", "सूत्र इस्तेमाल करें", "उत्तर जांचें")
]


def locale(language: str) -> Locale:
    return Locale.objects.get(language_code=language)


def ensure_site() -> None:
    """The site, once (`site()` itself builds a new one on every call)."""
    from cms.models import HomePage

    if not HomePage.objects.exists():
        site()


def home(language: str) -> Page:
    """The home page of `language`'s tree (the site root's version)."""
    from cms.models import HomePage

    ensure_site()
    return HomePage.objects.get(locale__language_code=language)


def courses_index(language: str) -> CoursesIndexPage:
    from courses.site_setup import ensure_courses_index

    ensure_site()
    ensure_courses_index()
    return CoursesIndexPage.objects.get(locale__language_code=language)


def standard_page(language: str, slug: str, title: str, parent: Page | None = None) -> StandardPage:
    """A published page in `language`'s tree only."""
    parent = parent or home(language)
    page = StandardPage(
        title=title, slug=slug, locale=locale(language), body=[rich_text(f"<p>{title}</p>")]
    )
    parent.add_child(instance=page)
    page.save_revision().publish()
    page.refresh_from_db()
    return page


def hindi_only_page() -> StandardPage:
    return standard_page("hi", "hindi-sample", "केवल हिंदी पेज")


def english_only_page() -> StandardPage:
    return standard_page("en", "english-sample", "English only page")


def legal_page(language: str, slug: str, title: str) -> Any:
    """A published legal page in `language`'s tree only."""
    from cms.models import LegalPage

    page = LegalPage(
        title=title,
        slug=slug,
        locale=locale(language),
        version="1",
        body=[rich_text(f"<p>{title}</p>")],
    )
    home(language).add_child(instance=page)
    page.save_revision().publish()
    return page


def hindi_only_instructor() -> Any:
    from courses.models import Instructor

    return Instructor.objects.create(
        name="सीमा शर्मा", title="कला शिक्षिका", bio="चित्रकला सिखाती हैं।", locale=locale("hi")
    )


def hindi_page_under_renamed_parent() -> StandardPage:
    """A Hindi-only page under the Hindi version of an English page whose Hindi slug differs."""
    parent = standard_page("en", "resources", "Resources")
    hi_parent = ensure_translation(parent, "hi", title="संसाधन")
    Page.objects.filter(pk=hi_parent.pk).update(slug="sansadhan")
    hi_parent.refresh_from_db()
    hi_parent.set_url_path(hi_parent.get_parent())
    hi_parent.save(update_fields=["url_path"])
    return standard_page("hi", "worksheets", "वर्कशीट", parent=hi_parent)


def _lessons(chapter: ChapterPage, language: str, slugs: list[str], video: Any = None) -> None:
    for n, slug in enumerate(slugs, 1):
        values: dict[str, Any] = {"locale": locale(language)}
        if video is not None and n == len(slugs):
            values.update(kind="video", video=video)
        else:
            values["body"] = [rich_text(f"<h2>भाग {n}</h2><p>{words(400)}</p>")]
        lesson = LessonPage(title=f"पाठ {n}", slug=slug, **values)
        chapter.add_child(instance=lesson)
        lesson.save_revision().publish()


def hindi_only_course(
    slug: str = "hindi-sample-course", *, format: str = "text", video: bool = True,
    subject: Subject | None = None,
) -> CoursePage:  # fmt: skip
    """A published Hindi-only course: one chapter, a text lesson and (by default) a video lesson."""
    page = CoursePage(
        title="केवल हिंदी कोर्स", slug=slug, locale=locale("hi"), live=False, format=format,
        level="beginner", content_language="hi", short_description="हिंदी में सीखें",
        subject=subject or english_subject(), cover=make_image(), cover_alt="एक ब्लैकबोर्ड",
        outcomes=HINDI_OUTCOMES,
    )  # fmt: skip
    courses_index("hi").add_child(instance=page)
    revision = page.save_revision()
    chapter = ChapterPage(title="अध्याय 1", slug="adhyay-1", locale=locale("hi"))
    page.add_child(instance=chapter)
    chapter.save_revision().publish()
    lessons = ["pehla-path"] if format == "masterclass" else ["pehla-path", "doosra-path"]
    if format == "masterclass":
        _lessons(chapter, "hi", lessons, video=ready_video(title="हिंदी व्याख्यान"))
    else:
        _lessons(chapter, "hi", lessons, video=ready_video(title="हिंदी वीडियो") if video else None)
    revision.publish()
    page.refresh_from_db()
    return page


def english_only_course(slug: str = "english-only-course") -> CoursePage:
    return course("English only course", slug, chapters=1, lessons=2, resource_lesson=False)


def mixed_course() -> dict[str, Any]:
    """A bilingual course whose Hindi version has a lesson in the middle of chapter 1 and a whole
    chapter at the end that the English version lacks (Clarifications Q1)."""
    en = course("Mixed course", "mixed-course", chapters=2, lessons=2, resource_lesson=False)
    hi = translate_course(en, title="मिला-जुला कोर्स")
    hi_chapter_1 = ChapterPage.objects.child_of(hi).order_by("path").first()
    assert hi_chapter_1 is not None
    hi_lessons = list(LessonPage.objects.child_of(hi_chapter_1).order_by("path"))
    middle = LessonPage(
        title="बीच का पाठ", slug="beech-ka-path", locale=locale("hi"),
        body=[rich_text(f"<p>{words(400)}</p>")],
    )  # fmt: skip
    hi_lessons[1].add_sibling(pos="left", instance=middle)
    middle.save_revision().publish()
    extra = ChapterPage(title="अतिरिक्त अध्याय", slug="atirikt-adhyay", locale=locale("hi"))
    hi.add_child(instance=extra)
    extra.save_revision().publish()
    _lessons(extra, "hi", ["antim-path"])
    en.refresh_from_db()
    hi.refresh_from_db()
    middle.refresh_from_db()
    return {"en": en, "hi": hi, "middle": middle, "extra_chapter": extra}


def english_unpublished_course() -> dict[str, CoursePage]:
    """A bilingual course whose English version is unpublished while the Hindi one is live."""
    en = course("Geometry basics", "geometry-basics", chapters=1, lessons=2, resource_lesson=False)
    hi = translate_course(en, title="ज्यामिति की बुनियाद")
    en.unpublish()
    en.refresh_from_db()
    hi.refresh_from_db()
    return {"en": en, "hi": hi}


def hindi_only_subject(slug: str = "kala") -> Subject:
    return Subject.objects.create(name="कला", slug=slug, locale=locale("hi"))


def learning_path(language: str, slug: str, courses: list[CoursePage]) -> LearningPath:
    path = LearningPath(title=f"Path {slug}", slug=slug, locale=locale(language))
    path.items = [PathItem(course=c, locale=path.locale) for c in courses]
    path.save()
    path.save_revision().publish()
    return path


def hindi_only_learning_path(courses: list[CoursePage]) -> LearningPath:
    return learning_path("hi", "hindi-path", courses)


def hindi_only_question(slug: str = "hindi-sample-question") -> Any:
    from qa.models import AnswersIndexPage, QuestionPage
    from qa.site_setup import ensure_answers_index

    ensure_answers_index()
    index = AnswersIndexPage.objects.get(locale__language_code="hi")
    page = QuestionPage(
        title="भिन्न को कैसे जोड़ें?", slug=slug, locale=locale("hi"), live=False,
        question="दो भिन्नों को जोड़ना उदाहरण से समझाइए।", subject=english_subject(),
        video=ready_video(title="उत्तर: भिन्न"),
    )  # fmt: skip
    index.add_child(instance=page)
    page.save_revision().publish()
    page.refresh_from_db()
    return page


def english_only_question(slug: str = "english-only-question") -> Any:
    from qa.tests.factories import question

    return question("How do I add fractions?", slug)


def hindi_only_article(slug: str = "hindi-sample-article") -> Any:
    from blog.tests.factories import article

    ensure_blogs()
    return article("हिंदी लेख", slug, language="hi")


def english_only_article(slug: str = "english-only-article") -> Any:
    from blog.tests.factories import article

    ensure_blogs()
    return article("English article", slug)


def ensure_blogs() -> None:
    """Both blogs, published (`blog_site()` would build a second site)."""
    from blog.content import ensure_blog_pages
    from blog.models import BlogIndexPage

    ensure_site()
    ensure_blog_pages()
    for index in BlogIndexPage.objects.filter(live=False):
        index.save_revision().publish()
