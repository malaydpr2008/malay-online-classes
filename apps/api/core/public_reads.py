"""Every public read of content, registered for the "no lost content" guard (slice 018d R9).

Each `Case` reads one public endpoint the way the website does, for one reader language, and
reports which items it returned and in which language each was shown. The guard
(`core/tests/test_no_lost_content.py`) builds an English-only and a Hindi-only item of the case's
kind and fails when a read loses either of them for either reader.

**Adding a public read?** Register it here (and list its URL names in `endpoints`), or the URL check
in the guard fails. A read that serves no content (session, health…) goes in `NOT_CONTENT` there.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from django.test import Client

# identity (path, slug or "course/lesson") → shown language, or None when the payload doesn't say
Shown = dict[str, str | None]


@dataclass(frozen=True)
class Case:
    name: str
    kind: str  # page · course · lesson · question · article · subject · path · share
    read: Callable[[Client, str, list[str]], Shown]
    endpoints: tuple[str, ...] = ()
    pending: str = ""  # the story that fixes it; the guard marks the case xfail(strict) meanwhile
    notes: str = field(default="", compare=False)


def _get(client: Client, url: str, language: str, **params: Any) -> Any:
    response = client.get(url, {"locale": language, **params})
    return response.json() if response.status_code == 200 else None


def _one(client: Client, url: str, language: str, identity: str, **params: Any) -> Shown:
    data = _get(client, url, language, **params)
    return {identity: data.get("content_locale")} if data else {}


def _cards(data: Any, key: str = "slug") -> Shown:
    rows = (data or {}).get("results", []) if isinstance(data, dict) else (data or [])
    return {row[key]: row.get("content_locale") for row in rows}


def cms_page(client: Client, language: str, identities: list[str]) -> Shown:
    found: Shown = {}
    for path in identities:
        found |= _one(client, "/api/v1/cms/pages/resolve/", language, path, path=path)
    return found


def catalog(client: Client, language: str, identities: list[str]) -> Shown:
    return _cards(_get(client, "/api/v1/courses/", language))


def course_detail(client: Client, language: str, identities: list[str]) -> Shown:
    found: Shown = {}
    for slug in identities:
        found |= _one(client, f"/api/v1/courses/{slug}/", language, slug)
    return found


def lesson_detail(client: Client, language: str, identities: list[str]) -> Shown:
    found: Shown = {}
    for identity in identities:
        course, lesson = identity.split("/")
        data = _get(client, f"/api/v1/courses/{course}/lessons/{lesson}/", language)
        if data:
            found[identity] = data["lesson"].get("content_locale")
    return found


def rows(client: Client, language: str, identities: list[str]) -> Shown:
    data = _get(client, "/api/v1/courses/rows/", language) or {}
    found: Shown = {}
    for row in data.get("subjects", []):
        found |= _cards(row["courses"])
    return found


def subjects_list(client: Client, language: str, identities: list[str]) -> Shown:
    return _cards(_get(client, "/api/v1/subjects/", language))


def subject_detail(client: Client, language: str, identities: list[str]) -> Shown:
    found: Shown = {}
    for slug in identities:
        found |= _one(client, f"/api/v1/subjects/{slug}/", language, slug)
    return found


def paths_list(client: Client, language: str, identities: list[str]) -> Shown:
    return _cards(_get(client, "/api/v1/learning-paths/", language))


def path_detail(client: Client, language: str, identities: list[str]) -> Shown:
    found: Shown = {}
    for slug in identities:
        found |= _one(client, f"/api/v1/learning-paths/{slug}/", language, slug)
    return found


def masterclass(client: Client, language: str, identities: list[str]) -> Shown:
    found: Shown = {}
    for slug in identities:
        data = _get(client, f"/api/v1/masterclasses/{slug}/", language)
        if data:
            found[slug] = data["course"].get("content_locale")
    return found


def _sitemap(client: Client, section: str, identities: list[str], prefix: str) -> Shown:
    response = client.get(f"/api/v1/seo/sitemap/{section}/")
    entries = response.json()["entries"] if response.status_code == 200 else []
    by_path = {entry["path"]: entry["locales"] for entry in entries}
    found: Shown = {}
    for identity in identities:
        locales = by_path.get(f"{prefix}{identity}")
        if locales is not None:
            found[identity] = locales[0] if len(locales) == 1 else None
    return found


def sitemap_pages(client: Client, language: str, identities: list[str]) -> Shown:
    return _sitemap(client, "pages", identities, "")


def sitemap_courses(client: Client, language: str, identities: list[str]) -> Shown:
    return _sitemap(client, "courses", identities, "/courses/")


def sitemap_lessons(client: Client, language: str, identities: list[str]) -> Shown:
    return _sitemap(client, "lessons", identities, "/courses/")


def _course_key(slug: str) -> Any:
    from courses.models import CoursePage

    return CoursePage.objects.filter(slug=slug).values_list("translation_key", flat=True).first()


def _lesson_key(identity: str) -> Any:
    from courses.models import LessonPage

    lesson = identity.split("/")[1]
    return LessonPage.objects.filter(slug=lesson).values_list("translation_key", flat=True).first()


def course_card(client: Client, language: str, identities: list[str]) -> Shown:
    from sharing.cards import resolve_card

    return {
        slug: None
        for slug in identities
        if resolve_card("course", str(_course_key(slug)), language) is not None
    }


def engagement_course(client: Client, language: str, identities: list[str]) -> Shown:
    from core.languages import shown_language
    from engagement.targets import resolve

    found: Shown = {}
    for slug in identities:
        target = resolve("course", _course_key(slug))
        if target is not None:
            found[slug] = shown_language(target.page)
    return found


def engagement_lesson(client: Client, language: str, identities: list[str]) -> Shown:
    from core.languages import shown_language
    from engagement.targets import resolve

    found: Shown = {}
    for identity in identities:
        target = resolve("lesson", _lesson_key(identity))
        if target is not None:
            found[identity] = shown_language(target.page)
    return found


def lesson_facts(client: Client, language: str, identities: list[str]) -> Shown:
    from courses.public import public_lesson_facts

    return {identity: None for identity in identities if public_lesson_facts(_lesson_key(identity))}


def questions_list(client: Client, language: str, identities: list[str]) -> Shown:
    return _cards(_get(client, "/api/v1/questions/", language, page_size=100))


def question_detail(client: Client, language: str, identities: list[str]) -> Shown:
    found: Shown = {}
    for slug in identities:
        found |= _one(client, f"/api/v1/questions/{slug}/", language, slug)
    return found


def _question_key(slug: str) -> Any:
    from qa.models import QuestionPage

    return QuestionPage.objects.filter(slug=slug).values_list("translation_key", flat=True).first()


def sitemap_questions(client: Client, language: str, identities: list[str]) -> Shown:
    return _sitemap(client, "questions", identities, "/answers/")


def question_card(client: Client, language: str, identities: list[str]) -> Shown:
    from sharing.cards import resolve_card

    return {
        slug: None
        for slug in identities
        if resolve_card("question", str(_question_key(slug)), language) is not None
    }


def engagement_question(client: Client, language: str, identities: list[str]) -> Shown:
    from core.languages import shown_language
    from engagement.targets import resolve

    found: Shown = {}
    for slug in identities:
        target = resolve("question", _question_key(slug))
        if target is not None:
            found[slug] = shown_language(target.page)
    return found


def qa_highlights(client: Client, language: str, identities: list[str]) -> Shown:
    from django.utils import translation

    from cms.blocks.qa_highlights import QaHighlightsBlock

    block = QaHighlightsBlock()
    value = block.to_python({"source": "latest", "limit": 50})
    with translation.override(language):
        return _cards(block.get_api_representation(value)["cards"])


def _indexed() -> None:
    """Search reads need the index the guard's items were made after (test-only reads)."""
    from search import indexing

    indexing.rebuild()
    indexing.embed_pending()


def search_questions(client: Client, language: str, identities: list[str]) -> Shown:
    _indexed()
    paths = {f"/answers/{slug}": slug for slug in identities}
    found: Shown = {}
    for query in ("add fractions", "भिन्न जोड़ें"):  # the guard's two items (language_fixtures)
        data = _get(client, "/api/v1/search/question/", language, q=query) or {}
        for row in data.get("results", []):
            if row["path"] in paths:
                found[paths[row["path"]]] = row.get("content_locale")
    return found


def similar_questions(client: Client, language: str, identities: list[str]) -> Shown:
    from django.conf import settings
    from django.test import override_settings

    from qa.models import QuestionPage
    from qa.selectors import similar_payload

    _indexed()
    found: Shown = {}
    with override_settings(SEARCH={**settings.SEARCH, "SIMILAR_MIN": 0.3}):
        for slug in identities:
            page = QuestionPage.objects.filter(slug=slug).first()
            if page is not None:
                found |= {
                    row["slug"]: row.get("content_locale")
                    for row in similar_payload(page.title, language)["results"]
                    if row["slug"] == slug
                }
    return found


CASES: list[Case] = [
    Case("cms_page_by_path", "page", cms_page, ("cms-page-resolve",)),
    Case("sitemap_pages", "page", sitemap_pages, ("seo-sitemap-section",)),
    Case("catalog", "course", catalog, ("courses-catalog",)),
    Case("catalog_rows", "course", rows, ("courses-rows",)),
    Case("course_detail", "course", course_detail, ("courses-detail",)),
    Case("sitemap_courses", "course", sitemap_courses, ("seo-sitemap-section",)),
    Case("course_card", "course", course_card, ("og-card",)),
    Case("engagement_course", "course", engagement_course, ("me-like", "comments")),
    Case("masterclass", "masterclass", masterclass, ("masterclasses-detail",)),
    Case("lesson_detail", "lesson", lesson_detail, ("courses-lesson",)),
    Case("sitemap_lessons", "lesson", sitemap_lessons, ("seo-sitemap-section",)),
    Case("engagement_lesson", "lesson", engagement_lesson, ("me-like", "comments")),
    Case("lesson_facts", "lesson", lesson_facts, ("me-progress-lesson",)),
    Case("subjects_list", "subject", subjects_list, ("subjects-list",)),
    Case("subject_detail", "subject", subject_detail, ("subjects-detail",)),
    Case("paths_list", "path", paths_list, ("learning-paths-list",)),
    Case("path_detail", "path", path_detail, ("learning-paths-detail",)),
    Case("questions_list", "question", questions_list, ("questions-list",)),
    Case("question_detail", "question", question_detail, ("questions-detail",)),
    Case("sitemap_questions", "question", sitemap_questions, ("seo-sitemap-section",)),
    Case("question_card", "question", question_card, ("og-card",)),
    Case("engagement_question", "question", engagement_question, ("me-like", "comments")),
    Case("qa_highlights", "question", qa_highlights, ("cms-page-resolve",)),
    Case("search_questions", "question", search_questions, ("search-kind",)),
    Case("similar_questions", "question", similar_questions, ("questions-similar",)),
]
