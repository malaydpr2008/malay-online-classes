"""Preview cards: what a card shows, its version and its URL (slice 008, research R2 and R3).

A card is derived from published content; it is never stored as content. Its URL carries a version
hash of everything drawn on it, so WhatsApp and Facebook fetch a new image when the title, subject
colour, format or picture changes (FR-004).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from django.conf import settings
from wagtail.models import Page

from courses.models import CoursePage, Format, LearningPath, LessonPage, Subject, course_of
from courses.public import (
    localized_page,
    localized_snippet,
    public_courses,
    public_lessons_by_key,
    public_paths,
    public_subjects,
)
from qa.models import QuestionPage
from qa.public import public_questions

# Bump when the drawing changes: every card gets a new URL and is re-rendered.
TEMPLATE_VERSION = "2"
WIDTH, HEIGHT = 1200, 630

COURSE, MASTERCLASS, LESSON, PATH, SUBJECT, QUESTION, PAGE, SITE = (
    "course",
    "masterclass",
    "lesson",
    "path",
    "subject",
    "question",
    "page",
    "site",
)
ARTICLE, BLOG = "article", "blog"  # slice 018
KINDS = (COURSE, MASTERCLASS, LESSON, PATH, SUBJECT, QUESTION, PAGE, SITE, ARTICLE, BLOG)
LANGUAGES = ("en", "hi")

# Badges are part of the picture, so they live here (the API has no gettext catalogues).
BADGES: dict[str, dict[str, str]] = {
    COURSE: {"en": "Course", "hi": "कोर्स"},
    MASTERCLASS: {"en": "Masterclass", "hi": "मास्टरक्लास"},
    LESSON: {"en": "Lesson", "hi": "पाठ"},
    PATH: {"en": "Learning path", "hi": "लर्निंग पाथ"},
    SUBJECT: {"en": "Subject", "hi": "विषय"},
    QUESTION: {"en": "Answer", "hi": "उत्तर"},
    ARTICLE: {"en": "Article", "hi": "लेख"},
    BLOG: {"en": "Blog", "hi": "ब्लॉग"},
}
# Blog list cards (kind `blog`, key `home` or `{category|tag|author}-{slug}`), worded as the pages.
BLOG_TITLES: dict[str, dict[str, str]] = {
    "category": {"en": "Articles in {name}", "hi": "{name} के लेख"},
    "tag": {"en": "Tagged {name}", "hi": "टैग: {name}"},
    "author": {"en": "Articles by {name}", "hi": "{name} के लेख"},
}
FREE = {"en": "Free", "hi": "निःशुल्क"}
SITE_NAME = "Malay Online Classes"

# Fixed cards for home and the listing routes (kind `site`).
SITE_CARDS: dict[str, dict[str, str]] = {
    "home": {
        "en": "Free courses and video answers in English and Hindi",
        "hi": "अंग्रेज़ी और हिंदी में निःशुल्क कोर्स और वीडियो उत्तर",
    },
    "courses": {"en": "Free courses", "hi": "निःशुल्क कोर्स"},
    "paths": {"en": "Learning paths", "hi": "लर्निंग पाथ"},
    "answers": {"en": "Video answers", "hi": "वीडियो उत्तर"},
}


@dataclass(frozen=True)
class Card:
    kind: str
    key: str
    locale: str
    title: str
    badge: str = ""
    colour: str = "navy"
    picture: Any = None  # a Wagtail image, drawn on the right when present
    byline: str = ""  # a line under the title (article authors)
    free: bool = True  # "· Free" after the badge (not for articles)

    @property
    def picture_id(self) -> str:
        image = self.picture
        if image is None:
            return ""
        return f"{image.pk}:{getattr(image, 'file_hash', '') or image.file.name}"

    @property
    def version(self) -> str:
        parts = [
            TEMPLATE_VERSION,
            self.kind,
            self.key,
            self.locale,
            self.title,
            self.badge,
            self.colour,
            self.picture_id,
        ]
        # only when set, so the cards made before slice 018 keep their URLs
        if self.byline:
            parts.append(self.byline)
        if not self.free:
            parts.append("not-free")
        return hashlib.sha256("\x1f".join(parts).encode()).hexdigest()[:10]

    @property
    def url(self) -> str:
        return f"/og/{self.kind}/{self.key}/{self.locale}-{self.version}.jpg"

    @property
    def relative_file(self) -> str:
        """Where the rendered JPEG lives under MEDIA_ROOT (Caddy serves it from there)."""
        return f"og/{self.kind}/{self.key}/{self.locale}-{self.version}.jpg"


def seo_image(card: Card) -> dict[str, Any]:
    """The `seo.image` shape the web already reads (src, width, height, alt, sources)."""
    return {"src": card.url, "width": WIDTH, "height": HEIGHT, "alt": card.title, "sources": []}


def _language(locale: str) -> str:
    return locale if locale in LANGUAGES else settings.LANGUAGE_CODE[:2]


def _badge(kind: str, locale: str) -> str:
    return BADGES.get(kind, {}).get(locale, "")


# ── Cards per content type (the served page in `locale`, English when not translated) ──────


def course_card(course: CoursePage, locale: str) -> Card:
    served, _ = localized_page(course, locale)
    kind = MASTERCLASS if course.format == Format.MASTERCLASS else COURSE
    return Card(
        kind=kind,
        key=str(course.translation_key),
        locale=locale,
        title=served.title,
        badge=_badge(kind, locale),
        colour=course.subject.colour if course.subject_id else "navy",
        picture=course.cover,
    )


def lesson_card(lesson: LessonPage, locale: str, course: CoursePage | None = None) -> Card:
    served, _ = localized_page(lesson, locale)
    course = course or course_of(lesson)
    poster = lesson.video.poster if lesson.video_id and lesson.video else None
    return Card(
        kind=LESSON,
        key=str(lesson.translation_key),
        locale=locale,
        title=served.title,
        badge=_badge(LESSON, locale),
        colour=course.subject.colour if course and course.subject_id else "navy",
        picture=poster or (course.cover if course else None),
    )


def path_card(path: LearningPath, locale: str) -> Card:
    served = localized_snippet(path, locale)
    return Card(
        kind=PATH,
        key=str(path.translation_key),
        locale=locale,
        title=served.title,
        badge=_badge(PATH, locale),
        picture=path.cover,
    )


def subject_card(subject: Subject, locale: str) -> Card:
    served = localized_snippet(subject, locale)
    return Card(
        kind=SUBJECT,
        key=str(subject.translation_key),
        locale=locale,
        title=served.name,
        badge=_badge(SUBJECT, locale),
        colour=subject.colour,
    )


def question_card(question: QuestionPage, locale: str) -> Card:
    served, _ = localized_page(question, locale)
    poster = question.video.poster if question.video_id and question.video else None
    return Card(
        kind=QUESTION,
        key=str(question.translation_key),
        locale=locale,
        title=served.title,
        badge=_badge(QUESTION, locale),
        colour=question.subject.colour if question.subject_id else "navy",
        picture=poster,
    )


def page_card(page: Page, locale: str) -> Card:
    """A CMS page without an uploaded social image (the home page uses the `site/home` card)."""
    if page.depth <= 2 or type(page).__name__ == "HomePage":
        return site_card("home", locale)
    return Card(kind=PAGE, key=str(page.translation_key), locale=locale, title=page.title)


def site_card(name: str, locale: str) -> Card:
    titles = SITE_CARDS[name]
    return Card(kind=SITE, key=name, locale=locale, title=titles.get(locale, titles["en"]))


def article_card(page: Any, locale: str) -> Card:
    """The version in `locale` when it is public, else the original (ADR-0016)."""
    from blog import public as blog_public

    versions = blog_public.versions(page.translation_key)
    served = next((v for v in versions if v.locale.language_code == locale), None)
    served = served or (versions[0] if versions else page)
    chosen = served.category
    category = (
        blog_public.localized([chosen], locale).get(chosen.translation_key) if chosen else None
    )
    authors = [link.author for link in served.article_authors.select_related("author")]
    names = blog_public.localized(authors, locale)
    return Card(
        kind=ARTICLE,
        key=str(page.translation_key),
        locale=locale,
        title=served.title,
        badge=category.name if category else _badge(ARTICLE, locale),
        picture=served.cover,
        byline=", ".join(names[a.translation_key].name for a in authors),
        free=False,
    )


def blog_card(name: str, locale: str) -> Card | None:
    """`home`, or `{category|tag|author}-{slug}` of an existing item; None otherwise."""
    from blog import public as blog_public
    from blog.content import TITLES
    from blog.models import Author, BlogCategory
    from courses.models import Tag

    if name == "home":
        index = blog_public.blog(locale)
        title = index.title if index else TITLES.get(locale, TITLES["en"])
        return Card(kind=BLOG, key=name, locale=locale, title=title, badge=_badge(BLOG, locale))
    kind, _, slug = name.partition("-")
    model: Any = {"category": BlogCategory, "tag": Tag, "author": Author}.get(kind)
    found = model.objects.filter(slug=slug).first() if model and slug else None
    if found is None:
        return None
    item = blog_public.localized([found], locale)[found.translation_key]
    titles = BLOG_TITLES[kind]
    return Card(
        kind=BLOG,
        key=name,
        locale=locale,
        title=titles.get(locale, titles["en"]).format(name=item.name),
        badge=_badge(BLOG, locale),
        picture=getattr(item, "photo", None),
    )


# ── Resolution for the image view: (kind, key, locale) → the current card of public content ──


def resolve_card(kind: str, key: str, locale: str) -> Card | None:
    if locale not in LANGUAGES or kind not in KINDS:
        return None
    if kind == SITE:
        return site_card(key, locale) if key in SITE_CARDS else None
    if kind == BLOG:
        from blog import public as blog_public

        return blog_card(key, locale) if blog_public.blog_live(locale) else None
    try:
        uuid = UUID(key)
    except ValueError:
        return None
    if kind in (COURSE, MASTERCLASS):
        course = public_courses().filter(translation_key=uuid).select_related("subject").first()
        if course is None:
            return None
        card = course_card(course, locale)
        return card if card.kind == kind else None
    if kind == LESSON:
        lesson = public_lessons_by_key([uuid]).get(uuid)
        return lesson_card(lesson, locale) if lesson else None
    if kind == PATH:
        path = public_paths().filter(translation_key=uuid).first()
        return path_card(path, locale) if path else None
    if kind == SUBJECT:
        subject = public_subjects().filter(translation_key=uuid).first()
        return subject_card(subject, locale) if subject else None
    if kind == QUESTION:
        question = public_questions().filter(translation_key=uuid).first()
        return question_card(question, locale) if question else None
    if kind == ARTICLE:
        from blog import public as blog_public

        article = blog_public.original(uuid)
        return article_card(article, locale) if article else None
    return _page_card(uuid, locale)


def _page_card(key: UUID, locale: str) -> Card | None:
    from cms.models import LegalPage, StandardPage
    from donations.models import DonatePage
    from institute.models import InstitutePage

    pages = (
        Page.objects.live()
        .public()
        .type(StandardPage, LegalPage, DonatePage, InstitutePage)
        .filter(translation_key=key)
    )
    found = pages.filter(locale__language_code=locale).first() or pages.first()
    page = found.specific if found else None
    if page is None or page.noindex:
        return None
    card = page_card(page, _language(locale))
    return card if card.kind == PAGE else None
