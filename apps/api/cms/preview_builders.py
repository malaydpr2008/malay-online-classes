"""The admin preview draws every page type with its public layout (slice 018d US3, research R10).

`build(page, language)` → `{"kind": …, <kind>: payload}`. Each builder reuses the public payload
builder with the draft object; the draft and its draft parents skip the public checks (FR-016), the
items around it are still read through the public rules. Preview payloads never carry like counts,
open discussions or progress (contracts/api.md § 3).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from django.http import QueryDict
from wagtail.models import Page

from .models import BasePage

Payload = dict[str, Any]
Builder = Callable[[Any, str], tuple[str, Payload]]


def _page(page: BasePage, language: str) -> tuple[str, Payload]:
    from . import api
    from .paths import canonical_path

    path = (canonical_path(page) if page.pk else None) or f"/{page.slug}"
    return "page", api.page_payload(page, language=language, fallback=False, path=path)


def _parent(page: Page, model: type[Page], levels: int = 1) -> Any:
    """The stored ancestor `levels` up (live or a draft), by the draft's tree path."""
    path = page.path[: -levels * Page.steplen]
    return model.objects.get(path=path)


def _catalog(page: Any, language: str) -> tuple[str, Payload]:
    from courses.api import catalog_payload, stream_api

    data = catalog_payload(QueryDict(), language)
    return "courses_index", {**data, "title": page.title, "intro": stream_api(page.intro)}


def _course(page: Any, language: str) -> tuple[str, Payload]:
    from courses.api import course_payload, masterclass_payload

    if page.format == "masterclass":
        data = masterclass_payload(page, language)
        if data is not None:
            return "masterclass", data
    return "course", course_payload(page, language)


def _chapter(page: Any, language: str) -> tuple[str, Payload]:
    """A chapter previews as its course page, the chapter's draft in the curriculum (Q3)."""
    from courses.api import course_payload
    from courses.models import CoursePage
    from courses.public import previewing_pages

    course = _parent(page, CoursePage)
    with previewing_pages(page):
        return "course", course_payload(course, language)


def _lesson(page: Any, language: str) -> tuple[str, Payload]:
    from courses.api import lesson_payload
    from courses.models import ChapterPage, CoursePage
    from courses.public import previewing_pages

    chapter = _parent(page, ChapterPage)
    course = _parent(page, CoursePage, levels=2)
    with previewing_pages(chapter, page):
        data = lesson_payload(course, page.slug, language)
    if data is None:
        raise LookupError("the draft lesson was not placed in its course")
    return "lesson", data


def _answers(page: Any, language: str) -> tuple[str, Payload]:
    from courses.api import stream_api
    from qa.selectors import list_payload

    data = list_payload(QueryDict(), language)
    return "answers_index", {**data, "title": page.title, "intro": stream_api(page.intro)}


def _question(page: Any, language: str) -> tuple[str, Payload]:
    from qa.selectors import detail_payload

    return "question", detail_payload(page, language)


def _article(page: Any, language: str) -> tuple[str, Payload]:
    from blog.api import article_detail

    return "article", article_detail(page, False, language)


def _builders() -> dict[type[Page], Builder]:
    from blog.models import ArticlePage
    from courses.models import ChapterPage, CoursePage, CoursesIndexPage, LessonPage
    from qa.models import AnswersIndexPage, QuestionPage

    return {
        BasePage: _page,
        CoursesIndexPage: _catalog,
        CoursePage: _course,
        ChapterPage: _chapter,
        LessonPage: _lesson,
        AnswersIndexPage: _answers,
        QuestionPage: _question,
        ArticlePage: _article,
    }


def builder_for(model: type[Page]) -> Builder | None:
    """The builder of the closest class in the page type's MRO, or None."""
    builders = _builders()
    return next((builders[cls] for cls in model.__mro__ if cls in builders), None)


def _quiet(kind: str, data: Payload) -> Payload:
    """No like counts, closed discussions (contracts/api.md § 3); progress is never in a payload."""
    if "like_count" in data:
        data["like_count"] = None
    if "allow_comments" in data:
        data["allow_comments"] = False
    for nested in ("lesson", "course"):
        inner = data.get(nested)
        if isinstance(inner, dict):
            _quiet(nested, inner)
    return data


def build(page: Page, language: str) -> Payload:
    """`{"kind": kind, kind: payload}`; raises LookupError when the type has no builder."""
    builder = builder_for(type(page))
    if builder is None:
        raise LookupError(f"no preview builder for {type(page).__name__}")
    kind, data = builder(page, language)
    key = {"courses_index": "catalog", "answers_index": "answers"}.get(kind, kind)
    return {"kind": kind, key: _quiet(kind, data)}
